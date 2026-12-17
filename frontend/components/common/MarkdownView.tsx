import ReactMarkdown from 'react-markdown';
import styles from './ui.module.css';

export function MarkdownView({ content }: { content: string }) {
  return <div className={styles.markdown}><ReactMarkdown skipHtml>{content}</ReactMarkdown></div>;
}
