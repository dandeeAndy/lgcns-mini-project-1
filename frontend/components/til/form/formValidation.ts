import type { TilInput } from '../types';

export function localToday() {
  const date = new Date();
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
}

export function firstTilError(fields: object): Record<string, string> {
  for (const key of ['title', 'categoryId', 'studyDate', 'content']) {
    const message = Reflect.get(fields, key);
    if (typeof message === 'string' && message.trim()) return { [key]: message };
  }
  return {};
}

export function validateTilInput(value: TilInput): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!value.title.trim()) errors.title = '제목을 입력하세요!';
  else if (value.title.length > 100) errors.title = '제목은 100자 이하로 입력하세요!';
  if (!Number.isInteger(value.categoryId) || value.categoryId < 1) errors.categoryId = '과목을 선택하세요!';
  if (!value.studyDate) errors.studyDate = '학습 날짜를 입력하세요!';
  else {
    const parsed = new Date(`${value.studyDate}T00:00:00Z`);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value.studyDate) || Number.isNaN(parsed.getTime()) || parsed.toISOString().slice(0, 10) !== value.studyDate)
      errors.studyDate = '날짜를 확인하세요!';
    else if (value.studyDate > localToday()) errors.studyDate = '오늘까지 선택하세요!';
  }
  if (!value.content.trim()) errors.content = 'TIL을 작성하세요!';
  else if (value.content.length > 20000) errors.content = 'TIL은 20,000자 이하로 작성하세요!';
  return firstTilError(errors);
}
