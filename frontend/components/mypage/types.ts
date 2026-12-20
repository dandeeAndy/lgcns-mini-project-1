/** 마이페이지가 쓰는 내 정보 (GET /api/members/me, PATCH /api/members/me/nickname 응답) */
export interface Member {
  id: number;
  username: string;
  email: string;
  nickname: string;
}

/**
 * 마이페이지 백엔드 호출. 실제 연결은 AuthenticatedMypage가 FE1의 lib/api로 만들어 MypageProvider에 넘긴다.
 * - me(): GET /api/members/me
 * - changeNickname(nickname): PATCH /api/members/me/nickname {nickname} → 바뀐 내 정보
 * - withdraw(password): POST /api/members/me/withdraw {password} → 204 (비밀번호가 틀리면 400, fields.password)
 * 실패하면 { status, fields } 모양으로 던집니다 (fields 예: { nickname: '이미 사용 중인 닉네임입니다' }).
 */
export interface MypageGateway {
  me(): Promise<Member>;
  changeNickname(nickname: string): Promise<Member>;
  withdraw(password: string): Promise<void>;
}

export const NICKNAME_MIN = 2;
export const NICKNAME_MAX = 20;
export const NICKNAME_HINT = `앞뒤 공백 제외 ${NICKNAME_MIN}~${NICKNAME_MAX}자`;

/** 서버 규칙과 같게 검사합니다(앞뒤 공백을 뺀 길이, 줄바꿈·제어 문자 불가). 문제가 없으면 빈 문자열 */
export function validateNickname(value: string): string {
  const nickname = value.trim();
  if (!nickname) return '닉네임을 입력하세요.';
  // 서버(Java)와 같은 방식으로 셉니다. 이모지는 2자로 셉니다.
  if (nickname.length < NICKNAME_MIN || nickname.length > NICKNAME_MAX) {
    return `닉네임은 앞뒤 공백을 빼고 ${NICKNAME_MIN}자 이상 ${NICKNAME_MAX}자 이하로 입력하세요.`;
  }
  if (/[\u0000-\u001f\u007f]/.test(nickname)) return '닉네임에 줄바꿈이나 제어 문자는 쓸 수 없어요.';
  return '';
}

export function statusOf(error: unknown): number | undefined {
  return typeof error === 'object' && error !== null && 'status' in error && typeof error.status === 'number'
    ? error.status : undefined;
}

/** 서버가 준 칸별 오류 문구 중 한 칸 (예: nickname, password) */
export function fieldError(error: unknown, field: string): string {
  if (typeof error !== 'object' || error === null || !('fields' in error)) return '';
  const fields: unknown = error.fields;
  if (typeof fields !== 'object' || fields === null) return '';
  const message = (fields as Record<string, unknown>)[field];
  return typeof message === 'string' ? message : '';
}

/** 서버가 준 칸별 오류 문구 중 닉네임 칸 */
export function nicknameFieldError(error: unknown): string {
  return fieldError(error, 'nickname');
}

export function errorMessage(error: unknown): string {
  const status = statusOf(error);
  if (status === 401) return '로그인이 끝났어요. 다시 로그인해 주세요.';
  if (status === 409) return '이미 사용 중인 닉네임입니다.';
  return '요청을 처리하지 못했어요. 잠시 후 다시 시도해 주세요.';
}
