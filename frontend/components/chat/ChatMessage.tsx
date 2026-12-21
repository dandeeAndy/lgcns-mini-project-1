import { ChatBubble, SourceChip, ToolTag, ProcessSteps } from "@/components/common/Chat";
import { MarkdownView } from "@/components/common/MarkdownView";
import type { ChatProgress, Message } from "@/lib/api/chat";
import styles from "./chat.module.css";

type ProgressProps = { steps: ChatProgress[]; open: boolean; onChange: (open: boolean) => void };

export function ProgressDetails({ steps, open, onChange }: ProgressProps) {
  if (!steps.length) return null;
  return <ProcessSteps open={open} onOpenChange={onChange}>
    <div className={styles.progress}>{steps.map((step, index) => <p key={index}>{step.message}</p>)}</div>
  </ProcessSteps>;
}

export function UserMessage({ id, children }: { id?: string; children: string }) {
  return <li id={id} className={styles.userMessage}>
    <span className={styles.srOnly}>나</span>
    <ChatBubble sender="me"><p>{children}</p></ChatBubble>
  </li>;
}

export function ChatMessage({ message, deleted, progress }: { message: Message; deleted: ReadonlySet<number>; progress?: ProgressProps }) {
  if (message.role === "USER") return <UserMessage id={"message-" + message.id}>{message.content}</UserMessage>;
  return <li className={styles.assistantTurn}>
    <span className={styles.srOnly}>학습 튜터</span>
    {progress && <ProgressDetails {...progress} />}
    <ChatBubble sender="tutor">
      <MarkdownView content={message.content} />
      {message.sources.length > 0 && (
        <ul className={styles.sources} aria-label="답변 출처">
          {message.sources.map(source => {
            const date = source.studyDate.match(/^\d{4}-(\d{2})-(\d{2})/);
            return <li key={source.postId}>
              {source.deleted || deleted.has(source.postId) ? <SourceChip>삭제된 글</SourceChip> : (
                <SourceChip href={"/tils/" + source.postId}>
                  {source.title}{date && <> · <time dateTime={source.studyDate}>{date[1]}/{date[2]}</time></>}
                </SourceChip>
              )}
            </li>;
          })}
        </ul>
      )}
      {message.toolName && <div className={styles.tool}><ToolTag>{message.toolName}</ToolTag></div>}
    </ChatBubble>
  </li>;
}
