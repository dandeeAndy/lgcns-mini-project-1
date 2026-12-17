"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from "react";
import { Brand } from "@/components/common/Brand";
import { getMember, logout } from "@/lib/api/auth";
import { ApiError, errorText } from "@/lib/api/client";
import { askQuestion, getMessages, getRooms, isSourceDeleted, type ChatProgress, type ChatRoom, type Message } from "@/lib/api/chat";
import { ChatMessage } from "./ChatMessage";
import styles from "./chat.module.css";

const limit = 500;

type UnansweredTurn = { question: string; progress: ChatProgress[]; partial?: string; error?: string };
type MemberState = { status: "checking" } | { status: "ready"; nickname: string } | { status: "error"; message: string };

function rememberRoom(id: number | null) {
  const url = new URL(window.location.href);
  if (id === null) url.searchParams.delete("room");
  else url.searchParams.set("room", String(id));
  window.history.replaceState(window.history.state, "", url);
}

export function ChatScreen({ initialRoomId }: { initialRoomId: number | null }) {
  const router = useRouter();
  const [member, setMember] = useState<MemberState>({ status: "checking" });
  const [memberRetry, setMemberRetry] = useState(0);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [unanswered, setUnanswered] = useState<UnansweredTurn | null>(null);
  const [turnProgress, setTurnProgress] = useState<Record<string, ChatProgress[]>>({});
  const [historyOpen, setHistoryOpen] = useState(true);
  const [rooms, setRooms] = useState<ChatRoom[]>([]);
  const [selectedRoomId, setSelectedRoomId] = useState(initialRoomId);
  const [roomsStatus, setRoomsStatus] = useState<"loading" | "ready" | "error">("loading");
  const [roomsError, setRoomsError] = useState("");
  const [roomsReload, setRoomsReload] = useState(0);
  const [roomsPage, setRoomsPage] = useState(0);
  const [hasOlderRooms, setHasOlderRooms] = useState(false);
  const [loadingOlderRooms, setLoadingOlderRooms] = useState(false);
  const [history, setHistory] = useState<"loading" | "ready" | "error">(initialRoomId ? "loading" : "ready");
  const [historyError, setHistoryError] = useState("");
  const [logoutError, setLogoutError] = useState("");
  const [reload, setReload] = useState(0);
  const [page, setPage] = useState(0);
  const [hasOlder, setHasOlder] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [deleted, setDeleted] = useState<Set<number>>(new Set());
  const knownSources = useRef(new Set<number>());
  const viewport = useRef<HTMLDivElement>(null);
  const saving = useRef(false);
  const loadingPage = useRef(false);
  const roomGeneration = useRef(0);
  const keepScroll = useRef<{ height: number; top: number } | null>(null);
  const nextMessageId = useRef(0);
  const activeQuestion = useRef<AbortController | null>(null);
  const skipRoomLoad = useRef<number | null>(null);
  const authenticated = member.status === "ready";

  useEffect(() => {
    const controller = new AbortController();
    getMember(controller.signal)
      .then(currentMember => {
        if (controller.signal.aborted) return;
        if (typeof currentMember?.nickname !== "string") throw new ApiError(502, "회원 정보를 읽지 못했어요.");
        setMember({ status: "ready", nickname: currentMember.nickname });
      })
      .catch(error => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          router.replace("/login?expired=1");
          return;
        }
        setMember({ status: "error", message: errorText(error, "로그인 상태를 확인하지 못했어요.") });
      });
    return () => controller.abort();
  }, [memberRetry, router]);

  useEffect(() => {
    if (!authenticated) return;

    const controller = new AbortController();
    getRooms(0, controller.signal)
      .then(result => {
        if (controller.signal.aborted) return;
        setRooms(result.rooms);
        setRoomsPage(0);
        setHasOlderRooms(result.older);
        setRoomsStatus("ready");
        setRoomsError("");
      })
      .catch(error => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          router.replace("/login?expired=1");
          return;
        }
        setRoomsStatus("error");
        setRoomsError(errorText(error, "대화방 목록을 불러오지 못했어요."));
      });
    return () => controller.abort();
  }, [authenticated, roomsReload, router]);

  useEffect(() => {
    if (!authenticated) return;
    if (selectedRoomId === null) return;
    if (skipRoomLoad.current === selectedRoomId) {
      skipRoomLoad.current = null;
      return;
    }
    const controller = new AbortController();
    getMessages(selectedRoomId, 0, controller.signal)
      .then(result => {
        if (controller.signal.aborted) return;
        setMessages(result.messages);
        setPage(0);
        setHasOlder(result.older);
        setHistory("ready");
        setHistoryError("");
      })
      .catch(error => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          router.replace("/login?expired=1");
          return;
        }
        setHistory("error");
        setHistoryError(errorText(error, "대화 기록을 불러오지 못했어요."));
      });
    return () => controller.abort();
  }, [authenticated, selectedRoomId, reload, router]);

  useEffect(() => () => activeQuestion.current?.abort(), []);

  useEffect(() => {
    const ids = new Set(messages.flatMap(message => message.sources.filter(source => !source.deleted).map(source => source.postId)));
    const controller = new AbortController();
    for (const id of ids) {
      if (knownSources.current.has(id)) continue;
      void isSourceDeleted(id, controller.signal).then(missing => {
        if (missing === undefined || controller.signal.aborted) return;
        knownSources.current.add(id);
        if (missing) setDeleted(previous => new Set(previous).add(id));
      }).catch(() => {});
    }
    return () => controller.abort();
  }, [messages]);

  useLayoutEffect(() => {
    const panel = viewport.current;
    if (!panel) return;
    const anchor = keepScroll.current;
    panel.scrollTop = anchor ? anchor.top + panel.scrollHeight - anchor.height : panel.scrollHeight;
    keepScroll.current = null;
  }, [messages, unanswered, history]);

  async function older() {
    if (selectedRoomId === null || !hasOlder || loadingPage.current) return;
    const generation = roomGeneration.current;
    loadingPage.current = true;
    setLoadingOlder(true);
    setHistoryError("");
    try {
      const result = await getMessages(selectedRoomId, page + 1);
      if (generation !== roomGeneration.current) return;
      if (viewport.current) keepScroll.current = { height: viewport.current.scrollHeight, top: viewport.current.scrollTop };
      setMessages(current => {
        const existing = new Set(current.map(item => item.id));
        return [...result.messages.filter(item => !existing.has(item.id)), ...current];
      });
      setPage(current => current + 1);
      setHasOlder(result.older);
    } catch (error) {
      if (generation !== roomGeneration.current) return;
      if (error instanceof ApiError && error.status === 401) router.replace("/login?expired=1");
      else setHistoryError(errorText(error, "이전 대화를 불러오지 못했어요."));
    } finally {
      loadingPage.current = false;
      setLoadingOlder(false);
    }
  }

  function selectRoom(roomId: number | null) {
    if (saving.current || selectedRoomId === roomId) return;
    roomGeneration.current += 1;
    rememberRoom(roomId);
    setSelectedRoomId(roomId);
    setMessages([]);
    setUnanswered(null);
    setTurnProgress({});
    setHistory(roomId === null ? "ready" : "loading");
    setHistoryError("");
    setHasOlder(false);
    setPage(0);
  }

  async function olderRooms() {
    if (!hasOlderRooms || loadingOlderRooms) return;
    setLoadingOlderRooms(true);
    try {
      const result = await getRooms(roomsPage + 1);
      setRooms(current => {
        const known = new Set(current.map(room => room.id));
        return [...current, ...result.rooms.filter(room => !known.has(room.id))];
      });
      setRoomsPage(current => current + 1);
      setHasOlderRooms(result.older);
      setRoomsError("");
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) router.replace("/login?expired=1");
      else setRoomsError(errorText(error, "이전 대화방을 불러오지 못했어요."));
    } finally {
      setLoadingOlderRooms(false);
    }
  }

  async function sendQuestion(question: string) {
    if (!question || question.length > limit || saving.current || !authenticated || history === "loading" || roomsStatus === "loading") return;
    saving.current = true;
    const controller = new AbortController();
    activeQuestion.current = controller;
    const steps: ChatProgress[] = [];
    setUnanswered({ question, progress: [] });
    try {
      const response = await askQuestion(question, selectedRoomId, {
        onProgress(progress) {
          steps.push(progress);
          setUnanswered(current => current && { ...current, progress: [...current.progress, progress] });
        },
        onDelta(partial) {
          setUnanswered(current => current && { ...current, partial });
        },
      }, controller.signal);
      const id = ++nextMessageId.current;
      const assistantId = "assistant-" + id;
      if (steps.length) setTurnProgress(previous => ({ ...previous, [assistantId]: steps }));
      if (selectedRoomId === null) {
        skipRoomLoad.current = response.roomId;
        rememberRoom(response.roomId);
        setSelectedRoomId(response.roomId);
      }
      setMessages(current => [
        ...current,
        { id: "user-" + id, role: "USER", content: question, sources: [] },
        { id: assistantId, role: "ASSISTANT", content: response.answer, sources: response.sources, toolName: response.toolName },
      ]);
      setRooms(current => [{ id: response.roomId, title: current.find(room => room.id === response.roomId)?.title ?? question.slice(0, 30), lastMessageAt: new Date().toISOString() },
        ...current.filter(room => room.id !== response.roomId)]);
      setRoomsReload(value => value + 1);
      setUnanswered(null);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error instanceof ApiError && error.status === 401) {
        router.replace("/login?expired=1");
        return;
      }
      setUnanswered({
        question,
        progress: [],
        error: error instanceof ApiError && error.status === 429
          ? "질문이 몰려 잠시 후 다시 시도해 주세요."
          : error instanceof ApiError && error.status === 503
            ? error.message
            : "튜터가 지금 답할 수 없어요. 잠시 후 다시 시도해 주세요.",
      });
    } finally {
      activeQuestion.current = null;
      saving.current = false;
    }
  }

  function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = draft.trim();
    if (!question || draft.length > limit || composerDisabled) return;
    setDraft("");
    void sendQuestion(question);
  }

  async function signOut() {
    setLogoutError("");
    try {
      await logout();
      router.replace("/login");
    } catch (error) {
      setLogoutError(errorText(error, "로그아웃하지 못했어요. 다시 시도해 주세요."));
    }
  }

  const waiting = unanswered !== null && !unanswered.error;
  const composerDisabled = !authenticated || waiting || history === "loading" || roomsStatus === "loading";

  const empty = authenticated && roomsStatus === "ready" && history === "ready" && messages.length === 0 && !unanswered;
  const historyFailed = history === "error" || roomsStatus === "error";

  return (
    <>
      <header className={styles.header}>
        <Brand href="/tils" />
        <nav className={styles.nav} aria-label="주 메뉴">
          <Link href="/tils">내 TIL</Link>
          <Link href="/tils/new">새 TIL 쓰기</Link>
          <Link href="/chat" aria-current="page" title="새 대화 시작" onNavigate={event => {
            event.preventDefault();
            selectRoom(null);
          }}>학습 튜터</Link>
        </nav>
        <details className={styles.account}>
          <summary aria-label="계정 메뉴">{member.status === "ready" ? member.nickname : "계정"}</summary>
          <div className={styles.accountMenu}>
            <button type="button" disabled={waiting} onClick={event => {
              selectRoom(null);
              event.currentTarget.closest("details")?.removeAttribute("open");
            }}>새 대화</button>
            <button type="button" onClick={signOut}>로그아웃</button>
          </div>
        </details>
      </header>
      <main className={historyOpen ? styles.main : styles.mainCollapsed}>
        <aside className={styles.historySidebar} aria-label="지난 대화 목록">
          <div className={styles.historyHeading}>
            {historyOpen && <h2>지난 대화</h2>}
            <button type="button" aria-label={historyOpen ? "지난 대화 접기" : "지난 대화 펼치기"}
              aria-expanded={historyOpen} aria-controls="history-list"
              onClick={() => setHistoryOpen(open => !open)} />
          </div>
          <div id="history-list" className={styles.historyList} hidden={!historyOpen}>
            {roomsStatus === "loading" && <p role="status">대화방을 불러오는 중…</p>}
            {waiting && selectedRoomId === null && <button type="button" disabled className={styles.selectedRoom}><span>{unanswered.question}</span></button>}
            {rooms.map(room => (
              <button key={room.id} type="button" aria-current={selectedRoomId === room.id ? "true" : undefined}
                className={selectedRoomId === room.id ? styles.selectedRoom : undefined}
                disabled={waiting} title={room.title} onClick={() => selectRoom(room.id)}><span>{room.title}</span></button>
            ))}
            {hasOlderRooms && <button type="button" disabled={loadingOlderRooms || waiting} onClick={() => void olderRooms()}>
              {loadingOlderRooms ? "불러오는 중…" : "대화방 더 보기"}
            </button>}
            {roomsError && roomsStatus === "ready" && <p role="alert">{roomsError}</p>}
          </div>
        </aside>
        <section className={empty ? styles.emptyConversation : styles.conversation} aria-labelledby="chat-title">
          <h1 className={styles.srOnly} id="chat-title">학습 튜터</h1>
          <div className={styles.transcript} ref={viewport} role="log" aria-label="대화 목록" tabIndex={0}>
            {member.status === "checking" && <p className={styles.empty} role="status">로그인 상태를 확인하는 중…</p>}
            {member.status === "error" && (
              <div className={styles.empty}>
                <p role="alert">{member.message}</p>
                <button type="button" className={styles.quietButton} onClick={() => {
                  setMember({ status: "checking" });
                  setMemberRetry(value => value + 1);
                }}>다시 확인하기</button>
              </div>
            )}
            {authenticated && (roomsStatus === "loading" || history === "loading") && <p className={styles.empty} role="status">대화 기록을 불러오는 중…</p>}
            {authenticated && historyFailed && (
              <div className={styles.historyNotice}>
                <div>
                  <p role="alert">대화 기록을 불러오지 못했어요.</p>
                  <p>새 질문은 계속 보낼 수 있어요.</p>
                </div>
                <button type="button" className={styles.quietButton} disabled={waiting} onClick={() => {
                  if (saving.current) return;
                  if (roomsStatus === "error") {
                    setRoomsStatus("loading");
                    setRoomsReload(value => value + 1);
                  }
                  if (history === "error") {
                    setHistory("loading");
                    setReload(value => value + 1);
                  }
                }}>다시 불러오기</button>
              </div>
            )}
            {empty && (
              <div className={styles.welcome}><h2>무엇을 공부해 볼까요?</h2><p>내 TIL을 바탕으로 궁금한 내용을 물어보세요.</p></div>
            )}
            <div>
              {hasOlder && (
                <div className={styles.more}>
                  <button type="button" className={styles.quietButton} onClick={older} disabled={loadingOlder}>
                    {loadingOlder ? "불러오는 중…" : "이전 대화 더 보기"}
                  </button>
                  {historyError && <p role="alert">{historyError}</p>}
                </div>
              )}
              <ol className={styles.messages}>
                {messages.map(message => <ChatMessage key={message.id} message={message} deleted={deleted}
                  progress={turnProgress[String(message.id)]} />)}
                {unanswered && (
                  <>
                    <li className={styles.userMessage}><span className={styles.srOnly}>나</span><p className={styles.question}>{unanswered.question}</p></li>
                    <li className={styles.pendingMessage}>
                      {unanswered.progress.length > 0 && (
                        <div className={styles.progress} role="status" aria-live="polite">
                          {unanswered.progress.map((item, index) => <p key={index}>{item.message}</p>)}
                        </div>
                      )}
                      {unanswered.error ? (
                        <div className={styles.replyError}>
                          <p role="alert">{unanswered.error}</p>
                          <button type="button" className={styles.quietButton} disabled={composerDisabled}
                            onClick={() => void sendQuestion(unanswered.question)}>다시 보내기</button>
                        </div>
                      ) : unanswered.partial ? <p className={styles.partial}>{unanswered.partial}</p> : unanswered.progress.length === 0 ? (
                        <p className={styles.waiting} role="status">내 TIL에서 찾는 중…</p>
                      ) : null}
                    </li>
                  </>
                )}
              </ol>
            </div>
          </div>
          <form className={styles.composer} onSubmit={send}>
            {logoutError && <p className={styles.alert} role="alert">{logoutError}</p>}
            <div className={styles.composeRow}>
              <label className={styles.srOnly} htmlFor="question">질문</label>
              <textarea id="question" rows={1} placeholder="내 TIL에 대해 물어보세요"
                maxLength={limit} value={draft} disabled={composerDisabled} aria-describedby="question-length"
                onChange={event => setDraft(event.target.value)}
                onKeyDown={event => {
                  if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }} />
              <span className={styles.count} id="question-length">{draft.length} / {limit}</span>
              <button className={styles.send} type="submit" disabled={composerDisabled || !draft.trim()}>보내기</button>
            </div>
          </form>
        </section>
      </main>
    </>
  );
}
