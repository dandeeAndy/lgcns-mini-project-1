/**
 * components/auth 또는 components/chat 바로 아래 파일에서 사용하는 예시
 *
 * import { FormField, Input, SourceChip, PromptComposer } from '../common';
 *
 * <FormField htmlFor="username" label="아이디" error={errors.username}>
 *   <Input id="username" name="username" aria-describedby="username-error"
 *     aria-invalid={!!errors.username} required />
 * </FormField>
 *
 * <SourceChip href={`/tils/${source.postId}`}>{source.title}</SourceChip>
 * <PromptComposer value={question} onChange={setQuestion} onSend={send} pending={pending} />
 *
 * 이벤트 함수는 클라이언트 컴포넌트에서 전달합니다.
 * 인증, API 요청, 전송 후 입력값 초기화는 사용하는 화면이 담당합니다.
 */
export * from './AppHeader';
export * from './AppLayout';
export * from './Button';
export * from './CategoryBadge';
export * from './ConfirmDialog';
export * from './MarkdownView';
export * from './Navigation';
export * from './Controls';
export * from './Feedback';
export * from './Chat';
export * from './TilCard';
