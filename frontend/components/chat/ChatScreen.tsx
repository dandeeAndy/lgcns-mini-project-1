"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from "react";
import { Brand } from "@/components/common/Brand";
import { getMember, logout } from "@/lib/api/auth";
import { ApiError, errorText } from "@/lib/api/client";
import { askQuestion, getMessages, isSourceDeleted, type ChatProgress, type Message } from "@/lib/api/chat";
import { ChatMessage } from "./ChatMessage";
import styles from "./chat.module.css";

const examples = [
  "내가 N+1 해결법을 뭐라고 정리했지?",
  "최근 7일 동안 뭐 공부했어?",
  "내가 제일 많이 공부한 과목은?",
  "최근 7일 TIL 중에 JPA 내용 정리해 줘",
];
const limit = 500;

type UnansweredTurn = { question: string; progress: ChatProgress[]; error?: string };
type MemberState = { status: "checking" } | { status: "ready"; nickname: string } | { status: "error"; message: string };

export function ChatScreen() {
  const router = useRouter();
  const [member, setMember] = useState<MemberState>({ status: "checking" });
  const [memberRetry, setMemberRetry] = useState(0);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [unanswered, setUnanswered] = useState<UnansweredTurn | null>(null);
  const [turnProgress, setTurnProgress] = useState<Record<string, ChatProgress[]>>({});
  const [historyOpen, setHistoryOpen] = useState(true);
  const [history, setHistory] = useState<"loading" | "ready" | "error">("loading");
  const [historyError, setHistoryError] = useState("");
  const [logoutError, setLogoutError] = useState("");
  const [reload, setReload] = useState(0);
  const [page, setPage] = useState(0);
  const [hasOlder, setHasOlder] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [deleted, setDeleted] = useState<Set<number>>(new Set());
  const knownSources = useRef(new Set<number>());
  const viewport = useRef<HTMLDivElement>(null);
  const composer = useRef<HTMLTextAreaElement>(null);
  const saving = useRef(false);
  const loadingPage = useRef(false);
  const keepScroll = useRef<{ height: number; top: number } | null>(null);
  const nextMessageId = useRef(0);
  const activeQuestion = useRef<AbortController | null>(null);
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
    getMessages(0, controller.signal)
      .then(result => {
        if (controller.signal.aborted) return;
        setMessages(result.messages);
        setPage(0);
        setHasOlder(result.older);
        setHistory("ready");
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
  }, [authenticated, reload, router]);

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
    if (!hasOlder || loadingPage.current) return;
    loadingPage.current = true;
    setLoadingOlder(true);
    setHistoryError("");
    try {
      const result = await getMessages(page + 1);
      if (viewport.current) keepScroll.current = { height: viewport.current.scrollHeight, top: viewport.current.scrollTop };
      setMessages(current => {
        const existing = new Set(current.map(item => item.id));
        return [...result.messages.filter(item => !existing.has(item.id)), ...current];
      });
      setPage(current => current + 1);
      setHasOlder(result.older);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) router.replace("/login?expired=1");
      else setHistoryError(errorText(error, "이전 대화를 불러오지 못했어요."));
    } finally {
      loadingPage.current = false;
      setLoadingOlder(false);
    }
  }

  async function sendQuestion(question: string) {
    if (!question || question.length > limit || saving.current || !authenticated || history === "loading") return;
    saving.current = true;
    const controller = new AbortController();
    activeQuestion.current = controller;
    const steps: ChatProgress[] = [];
    setUnanswered({ question, progress: [] });
    try {
      const response = await askQuestion(question, progress => {
        steps.push(progress);
        setUnanswered(current => current?.question === question
          ? { ...current, progress: [...current.progress, progress] } : current);
      }, controller.signal);
      const id = ++nextMessageId.current;
      const assistantId = "assistant-" + id;
      if (steps.length) setTurnProgress(previous => ({ ...previous, [assistantId]: steps }));
      setMessages(current => [
        ...current,
        { id: "user-" + id, role: "USER", content: question, sources: [] },
        { id: assistantId, role: "ASSISTANT", content: response.answer, sources: response.sources },
      ]);
      setUnanswered(null);
    } catch (error) {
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
  const composerDisabled = !authenticated || waiting || history === "loading";

  return (
    <>
      <header className={styles.header}>
        <Brand href="/tils" />
        <nav className={styles.nav} aria-label="주 메뉴">
          <Link href="/tils">내 TIL</Link>
          <Link href="/tils/new">새 TIL 쓰기</Link>
          <Link href="/chat" aria-current="page">학습 튜터</Link>
        </nav>
        <div className={styles.account}>
          {member.status === "ready" && <span>{member.nickname}</span>}
          <button type="button" onClick={signOut}>로그아웃</button>
        </div>
      </header>
      <main className={historyOpen ? styles.main : styles.mainCollapsed}>
        <aside className={styles.historySidebar} aria-label="지난 대화 목록">
          <div className={styles.historyHeading}>
            {historyOpen && <h2>지난 대화</h2>}
            <button type="button" aria-label={historyOpen ? "지난 대화 접기" : "지난 대화 펼치기"}
              aria-expanded={historyOpen} aria-controls="history-list"
              onClick={() => setHistoryOpen(open => !open)}>{historyOpen ? "접기" : "열기"}</button>
          </div>
          <div id="history-list" className={styles.historyList} hidden={!historyOpen}>
            {messages.filter(message => message.role === "USER").length === 0
              ? <p>지난 대화가 없어요.</p>
              : messages.filter(message => message.role === "USER").map(message => (
                <button key={message.id} type="button" onClick={() => {
                  document.getElementById("message-" + message.id)?.scrollIntoView({ block: "center", behavior: "smooth" });
                }}>{message.content}</button>
              ))}
          </div>
        </aside>
        <section className={styles.conversation} aria-labelledby="chat-title">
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
            {authenticated && history === "loading" && <p className={styles.empty} role="status">대화 기록을 불러오는 중…</p>}
            {authenticated && history === "error" && (
              <div className={styles.historyNotice}>
                <div>
                  <p role="alert">{historyError}</p>
                  <p>새 질문은 계속 보낼 수 있어요.</p>
                </div>
                <button type="button" className={styles.quietButton} disabled={waiting} onClick={() => {
                  if (saving.current) return;
                  setHistoryError("");
                  setHistory("loading");
                  setReload(value => value + 1);
                }}>다시 불러오기</button>
              </div>
            )}
            {history === "ready" && messages.length === 0 && !unanswered && (
              <p className={styles.empty}>내 TIL에서 다시 보고 싶은 내용을 물어보세요.</p>
            )}
            <div className={styles.thread}>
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
                    <li className={styles.assistantMessage}>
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
                      ) : unanswered.progress.length === 0 ? (
                        <p className={styles.waiting} role="status"><span className={styles.dots} aria-hidden="true"><i /><i /><i /></span>내 TIL에서 찾는 중…</p>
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
              <textarea id="question" ref={composer} rows={1} placeholder="내 TIL에 대해 물어보세요"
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
        <aside className={styles.suggestions} aria-labelledby="suggestions-title">
          <h2 id="suggestions-title">이렇게 물어보세요</h2>
          <ul>
            {examples.map(example => (
              <li key={example}><button type="button" disabled={composerDisabled} onClick={() => {
                setDraft(example);
                composer.current?.focus();
              }}>{example}</button></li>
            ))}
          </ul>
          <p>튜터는 내 TIL을 근거로 답해요. TIL에 없는 내용은 기록이 없다고 알려 줘요.</p>
        </aside>
      </main>
    </>
  );
}
