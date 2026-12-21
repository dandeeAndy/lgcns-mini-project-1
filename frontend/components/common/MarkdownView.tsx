'use client';

import { createContext, useContext } from 'react';
import type { Components } from 'react-markdown';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { Root, Element } from 'hast';
import styles from './styles/input.module.css';

// GFM이 생성한 체크박스에는 원문 위치가 없어 해당 목록 항목의 위치를 전달한다.
function taskPositions() {
  function walk(parent: Root | Element, item?: Element) {
    for (const child of parent.children) {
      if (child.type !== 'element') continue;
      if (child.tagName === 'input' && child.properties.type === 'checkbox') {
        child.position = item?.position;
      } else {
        walk(child, child.tagName === 'li' ? child : item);
      }
    }
  }
  return (tree: Root) => walk(tree);
}

interface MarkdownViewProps {
  content: string;
  preview?: boolean;
  onContentChange?: (content: string) => void;
  disabled?: boolean;
}

const TaskContext = createContext<MarkdownViewProps>({ content: '' });

const components: Components = {
  input: function TaskCheckbox({ node, checked }) {
    const { content, onContentChange, disabled } = useContext(TaskContext);
    const start = node?.position?.start.offset;
    const line = start === undefined ? '' : content.slice(start).split(/\r?\n/, 1)[0];
    const marker = /^(?:[-+*]|\d+[.)])[ \t]+\[[ xX]\]/.exec(line)?.[0];
    if (!marker || start === undefined || !onContentChange) {
      return <input type="checkbox" checked={checked} disabled />;
    }
    const offset = start + marker.length - 2;
    return (
      <input type="checkbox" checked={checked} aria-disabled={disabled}
        onClick={event => { if (disabled) event.preventDefault(); }}
        aria-label={line.slice(marker.length).trim() || '할 일'}
        onChange={event => !disabled && onContentChange(
          content.slice(0, offset) + (event.target.checked ? 'x' : ' ') + content.slice(offset + 1)
        )}
      />
    );
  },
  table: ({ children }) => (
    <div className={styles.tableScroll}>
      <table>{children}</table>
    </div>
  ),
};

export function MarkdownView(props: MarkdownViewProps) {
  return (
    <div className={props.preview ? styles.markdown + ' ' + styles.previewBox : styles.markdown}>
      <TaskContext.Provider value={props}>
        <ReactMarkdown skipHtml remarkPlugins={[remarkGfm]} rehypePlugins={[taskPositions]} components={components}>
          {props.content}
        </ReactMarkdown>
      </TaskContext.Provider>
    </div>
  );
}
