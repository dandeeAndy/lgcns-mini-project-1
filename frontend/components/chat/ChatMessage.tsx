import Link from "next/link";
import Markdown from "react-markdown";
import type { ChatProgress, Message } from "@/lib/api/chat";
import styles from "./chat.module.css";

type ProgressProps = { steps: ChatProgress[]; open: boolean; onChange: (open: boolean) => void };

export function ProgressDetails({ steps, open, onChange }: ProgressProps) {
  if (!steps.length) return null;
  return (
    <details className={styles.progressDetails} open={open}>
      <summary onClick={event => { event.preventDefault(); onChange(!open); }}>처리 과정 보기</summary>
      <div className={styles.progress}>{steps.map((step, index) => <p key={index}>{step.message}</p>)}</div>
    </details>
  );
}

export function ChatMessage({ message, deleted, progress }: { message: Message; deleted: ReadonlySet<number>; progress?: ProgressProps }) {
  const isUser = message.role === "USER";

  return (
    <li id={isUser ? "message-" + message.id : undefined} className={isUser ? styles.userMessage : styles.assistantTurn}>
      <span className={styles.srOnly}>{isUser ? "나" : "학습 튜터"}</span>
      {isUser ? <p className={styles.question}>{message.content}</p> : (
        <>
          {progress && <ProgressDetails {...progress} />}
          <div className={styles.assistantMessage}>
            <div className={styles.markdown}><Markdown>{message.content}</Markdown></div>
            {message.sources.length > 0 && (
              <ul className={styles.sources} aria-label="답변 출처">
                {message.sources.map(source => {
                  const date = source.studyDate.match(/^\d{4}-(\d{2})-(\d{2})/);
                  return (
                    <li key={source.postId}>
                      {source.deleted || deleted.has(source.postId) ? <span className={styles.deleted}>삭제된 글</span> : (
                        <Link className={styles.source} prefetch={false} href={"/tils/" + source.postId}>
                          {source.title}{date && <> · <time dateTime={source.studyDate}>{date[1]}/{date[2]}</time></>}
                        </Link>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}
            {message.toolName && <span className={styles.tool}>{message.toolName}</span>}
          </div>
        </>
      )}
    </li>
  );
}
