import { ApiError, request } from "./client";

export type Source = { postId: number; title: string; studyDate: string; deleted?: boolean };
export type Message = {
  id: string | number;
  role: "USER" | "ASSISTANT";
  content: string;
  sources: Source[];
  toolName?: string | null;
  createdAt?: string;
};

type RawMessage = Omit<Message, "sources"> & { sources?: Source[] | string | null };
type History = { content: RawMessage[]; number?: number; last?: boolean; totalPages?: number };
export type ChatRoom = { id: number; title: string; lastMessageAt: string };
type RoomPage = { content: ChatRoom[]; last?: boolean; totalPages?: number };

function sourcesOf(value: RawMessage["sources"]): Source[] {
  let sources: unknown = value;
  if (typeof value === "string") {
    try { sources = JSON.parse(value); } catch { return []; }
  }
  if (!Array.isArray(sources)) return [];
  const seen = new Set<number>();
  return sources.filter(source => {
    if (!Number.isSafeInteger(source?.postId) || source.postId < 1 || seen.has(source.postId) ||
      typeof source.title !== "string" || typeof source.studyDate !== "string") return false;
    seen.add(source.postId);
    return true;
  });
}

export async function getRooms(page: number, signal?: AbortSignal) {
  const result = await request<RoomPage>("chat/rooms?page=" + page + "&size=20", { signal });
  if (!Array.isArray(result?.content)) throw new ApiError(502, "대화방 목록 응답을 읽지 못했어요.");
  const rooms = result.content.filter(room => Number.isSafeInteger(room.id) && room.id > 0 && typeof room.title === "string");
  return { rooms, older: typeof result.last === "boolean" ? !result.last : (result.totalPages ?? 0) > page + 1 };
}

export async function getMessages(roomId: number, page: number, signal?: AbortSignal) {
  const result = await request<History | RawMessage[]>(
    "chat/messages?roomId=" + roomId + "&page=" + page + "&size=50", { signal },
  );
  const records = Array.isArray(result) ? result : result?.content;
  if (!Array.isArray(records)) throw new ApiError(502, "대화 기록 응답을 읽지 못했어요.");
  const messages = records.map(record => ({ ...record, sources: sourcesOf(record.sources) }));
  messages.sort((left, right) => (left.createdAt ?? "").localeCompare(right.createdAt ?? "")
    || (typeof left.id === "number" && typeof right.id === "number" ? left.id - right.id : 0));
  const older = !Array.isArray(result) && (typeof result.last === "boolean" ? !result.last : (result.totalPages ?? 0) > page + 1);
  return { messages, older };
}

export type ChatProgress = { step: string; message: string };
export type ChatDone = { roomId: number; answer: string; sources: Source[]; toolName?: string | null };

export async function askQuestion(
  question: string,
  roomId: number | null,
  events: {
    onProgress: (progress: ChatProgress) => void;
    onDelta: (answer: string) => void;
  },
  signal?: AbortSignal,
): Promise<ChatDone> {
  let response: Response;
  try {
    response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify(roomId === null ? { question } : { question, roomId }),
      cache: "no-store",
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(0, "튜터에 연결하지 못했어요. 네트워크 연결을 확인한 뒤 다시 보내 주세요.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => undefined);
    throw new ApiError(response.status, body?.message ?? body?.error?.message ?? "튜터에 연결하지 못했어요.");
  }
  if (!response.headers.get("content-type")?.toLowerCase().includes("text/event-stream") || !response.body) {
    throw new ApiError(502, "튜터 응답 형식을 읽지 못했어요.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let answer = "";
  let done: ChatDone | undefined;
  let terminal = false;

  function handleEvent(block: string) {
    let event = "";
    const data: string[] = [];
    for (const line of block.split("\n")) {
      if (line.startsWith(":") || !line) continue;
      const separator = line.indexOf(":");
      const field = separator < 0 ? line : line.slice(0, separator);
      const raw = separator < 0 ? "" : line.slice(separator + 1);
      const value = raw.startsWith(" ") ? raw.slice(1) : raw;
      if (field === "event") event = value;
      if (field === "data") data.push(value);
    }
    if (!event || !data.length) return;
    let payload: unknown;
    try {
      payload = JSON.parse(data.join("\n"));
    } catch {
      throw new ApiError(502, "튜터 응답을 읽지 못했어요.");
    }
    if (!payload || typeof payload !== "object") throw new ApiError(502, "튜터 응답을 읽지 못했어요.");
    const value = payload as Record<string, unknown>;
    if (event === "progress" && !terminal) {
      if (typeof value.step !== "string" || typeof value.message !== "string") throw new ApiError(502, "진행 상태를 읽지 못했어요.");
      events.onProgress({ step: value.step, message: value.message });
    }
    if (event === "delta" && !terminal) {
      if (typeof value.text !== "string") throw new ApiError(502, "답변을 읽지 못했어요.");
      answer += value.text;
      events.onDelta(answer);
    }
    if (event === "done" && !terminal) {
      if (typeof value.answer !== "string") throw new ApiError(502, "튜터 답변을 읽지 못했어요.");
      if (!Number.isSafeInteger(value.roomId) || (value.roomId as number) < 1) throw new ApiError(502, "대화방 번호를 읽지 못했어요.");
      done = {
        roomId: value.roomId as number,
        answer: value.answer || answer,
        sources: sourcesOf(value.sources as Source[] | string | null),
        toolName: typeof value.toolName === "string" ? value.toolName : null,
      };
      terminal = true;
    }
    if (event === "error" && !terminal) {
      terminal = true;
      throw new ApiError(value.code === "AI_RATE_LIMITED" ? 429 : 503,
        typeof value.message === "string" ? value.message : "튜터가 지금 답할 수 없어요.");
    }
  }

  try {
    while (!terminal) {
      const chunk = await reader.read();
      if (chunk.done) break;
      buffer += decoder.decode(chunk.value, { stream: true });
      buffer = buffer.replace(/\r\n|\r(?!$)/g, "\n");
      let boundary: number;
      while ((boundary = buffer.indexOf("\n\n")) !== -1) {
        const block = buffer.slice(0, boundary);
        buffer = buffer.slice(boundary + 2);
        handleEvent(block);
        if (terminal) break;
      }
    }
    if (!done) throw new ApiError(503, "튜터 응답이 중간에 끊겼어요.");
    return done;
  } catch (error) {
    if (signal?.aborted || error instanceof ApiError) throw error;
    throw new ApiError(0, "답변을 받는 중 연결이 끊겼어요. 네트워크 연결을 확인한 뒤 다시 보내 주세요.");
  } finally {
    await reader.cancel().catch(() => {});
  }
}

export async function isSourceDeleted(postId: number, signal: AbortSignal) {
  const response = await fetch("/api/tils/" + postId, { method: "HEAD", signal, cache: "no-store" });
  if (response.status === 404 || response.status === 410) return true;
  if (response.ok) return false;
  return undefined;
}
