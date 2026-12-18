import type { Category, TilGateway, TilListItem, TilPost } from '../types';

const categories: Category[] = ['Java', 'Spring', 'DB', 'Frontend', 'AI'].map((name, i) => ({ id: i + 1, name }));
const initialPosts: TilPost[] = [
  { id:1, categoryId:categories[4].id, categoryName:categories[4].name, studyDate:'2026-12-14', createdAt:'2026-12-14T12:00:00', updatedAt:null, title:'프롬프트를 .st 파일로 분리하기', content:'## 오늘 배운 것\n시스템 프롬프트를 코드에 문자열로 두지 않고 별도 파일로 관리한다.\n\n## 정리\n- 역할과 답변 규칙을 한 곳에서 수정한다.\n- 변경 후에는 답변을 다시 확인한다.', indexed:false },
  { id:2, categoryId:categories[4].id, categoryName:categories[4].name, studyDate:'2026-12-11', createdAt:'2026-12-11T12:00:00', updatedAt:null, title:'RAG 청크 크기 실험', content:'## 오늘 배운 것\n청크를 줄이니 짧은 질문의 검색 정확도는 올랐지만 긴 설명 질문은 문맥이 끊겼다.\n\n검색 결과와 답변을 함께 비교한다.', indexed:true },
  { id:3, categoryId:categories[1].id, categoryName:categories[1].name, studyDate:'2026-12-08', createdAt:'2026-12-08T12:00:00', updatedAt:null, title:'Security 필터 체인 정리', content:'## 오늘 배운 것\n- JWT 필터는 UsernamePasswordAuthenticationFilter 앞에 둔다\n- permitAll 경로: /api/auth/**\n\n## 헷갈린 것\n- 필터에서 예외가 나면 @RestControllerAdvice까지 가지 않는다', indexed:true },
  { id:4, categoryId:categories[2].id, categoryName:categories[2].name, studyDate:'2026-12-03', createdAt:'2026-12-03T12:00:00', updatedAt:null, title:'JPA 연관관계와 N+1', content:'## 문제\n회원 목록을 돌면서 `member.getTeam()`을 부르면 지연 로딩 때문에 쿼리가 회원 수만큼 더 나간다.\n\n## 해결\n```sql\nselect m from Member m join fetch m.team\n```\n\n- 목록 화면처럼 꼭 함께 쓰는 연관은 Fetch Join\n- 컬렉션은 `default_batch_fetch_size`로 묶어서 조회', indexed:true },
];

// 개발 서버 전용 예시 저장소입니다. 새로고침하면 초기화되며 실제 서버를 호출하지 않습니다.
let posts = structuredClone(initialPosts);
let nextId = 5;
function find(id: number) {
  const post = posts.find(item => item.id === id);
  if (!post) throw { status:404 };
  return post;
}
function toListItem(post: TilPost): TilListItem {
  const { id, categoryId, categoryName, title, studyDate, indexed } = post;
  const flat = post.content.replace(/\s+/g, ' ').trim();
  const preview = flat.length > 100 ? flat.slice(0, 100) + '…' : flat;
  return { id, categoryId, categoryName, title, studyDate, indexed, preview };
}

export const previewGateway: TilGateway = {
  async categories() { return structuredClone(categories); },
  async list({ categoryId, q, from, to, page }) {
    const size = 10;
    const filtered = posts.filter(post =>
      (categoryId === undefined || post.categoryId === categoryId) &&
      (!from || post.studyDate >= from) &&
      (!to || post.studyDate <= to) &&
      post.title.toLowerCase().includes(q.toLowerCase())
    ).sort((a, b) => b.studyDate.localeCompare(a.studyDate) || b.id - a.id);
    const totalPages = Math.ceil(filtered.length / size);
    return {
      content: filtered.slice(page * size, (page + 1) * size).map(toListItem),
      page, size, totalElements: filtered.length, totalPages,
      first: page === 0, last: page + 1 >= totalPages,
    };
  },
  async detail(id) { return structuredClone(find(id)); },
  async create(input) {
    const category = categories.find(item => item.id === input.categoryId);
    if (!category) throw { status:404 };
    const post = { ...input, categoryName:category.name, createdAt:new Date().toISOString(), updatedAt:null, id:nextId++, indexed:false };
    posts = [post, ...posts];
    return structuredClone(post);
  },
  async update(id, input) {
    const existing = find(id);
    const category = categories.find(item => item.id === input.categoryId);
    if (!category) throw { status:404 };
    const post = { ...existing, ...input, categoryName:category.name, updatedAt:new Date().toISOString(), indexed:false };
    posts = posts.map(item => item.id === id ? post : item);
    return structuredClone(post);
  },
  async remove(id) { find(id); posts = posts.filter(item => item.id !== id); },
};
