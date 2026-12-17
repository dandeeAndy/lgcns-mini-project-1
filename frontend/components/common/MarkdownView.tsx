import ReactMarkdown from 'react-markdown';
import styles from './styles/input.module.css';

export function MarkdownView({ content, preview = false }: { content: string; preview?: boolean }) {
  return <div className={preview ? styles.markdown + ' ' + styles.previewBox : styles.markdown}><ReactMarkdown skipHtml>{content}</ReactMarkdown></div>;
}
