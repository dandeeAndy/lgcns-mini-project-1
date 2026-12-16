export interface Category { id: number; name: string }
export interface TilPost {
  id: number; title: string; content: string; category: Category;
  studyDate: string; updatedAt?: string; indexed: boolean;
}
export interface TilInput { title: string; content: string; categoryId: number; studyDate: string }
export interface TilPage { content: TilPost[]; totalElements: number; totalPages: number }
/** FE1이 lib/api 클라이언트로 구현합니다. 화면 페이지 번호는 1부터, 이 계약은 0부터입니다. */
export interface TilGateway {
  categories(): Promise<Category[]>;
  list(query: { categoryId?: number; q: string; page: number; size: number }): Promise<TilPage>;
  detail(id: number): Promise<TilPost>;
  create(input: TilInput): Promise<TilPost>;
  update(id: number, input: TilInput): Promise<TilPost>;
  remove(id: number): Promise<void>;
}
export function errorMessage(error: unknown): string {
  const status = typeof error === 'object' && error !== null && 'status' in error ? error.status : undefined;
  if (status === 401) return '로그인이 끝났어요. 다시 로그인해 주세요.';
  if (status === 403) return '볼 수 없는 글입니다.';
  if (status === 404) return '글을 찾을 수 없습니다.';
  return '요청을 처리하지 못했어요. 잠시 후 다시 시도해 주세요.';
}
