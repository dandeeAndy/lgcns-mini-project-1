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

export async function getMessages(page: number, signal?: AbortSignal) {
  const result = await request<History | RawMessage[]>(
    "chat/messages?page=" + page + "&size=20&sort=createdAt,desc&sort=id,desc", { signal },
  );
  const records = Array.isArray(result) ? result : result?.content;
  if (!Array.isArray(records)) throw new ApiError(502, "대화 기록 응답을 읽지 못했어요.");
  const messages = records.map(record => ({ ...record, sources: sourcesOf(record.sources) }));
  messages.sort((left, right) => (left.createdAt ?? "").localeCompare(right.createdAt ?? "")
    || (typeof left.id === "number" && typeof right.id === "number" ? left.id - right.id : 0));
  const older = !Array.isArray(result) && (typeof result.last === "boolean" ? !result.last : (result.totalPages ?? 0) > page + 1);
  return { messages, older };
}

export async function askQuestion(question: string) {
  const result = await request<{ answer: string; sources?: Source[]; toolName?: string | null }>(
    "chat", { method: "POST", body: { question } },
  );
  if (typeof result?.answer !== "string") throw new ApiError(502, "튜터 답변을 읽지 못했어요.");
  return { ...result, sources: sourcesOf(result.sources) };
}

export async function isSourceDeleted(postId: number, signal: AbortSignal) {
  const response = await fetch("/api/tils/" + postId, { method: "HEAD", signal, cache: "no-store" });
  if (response.status === 404 || response.status === 410) return true;
  if (response.ok) return false;
  return undefined;
}
