import type { Member, MypageGateway } from '../types';

// 개발 서버 전용 예시 저장소입니다. 새로고침하면 초기화되며 실제 서버를 호출하지 않습니다.
// '공부왕'은 다른 회원이 쓰는 닉네임으로 보고 409를 흉내 냅니다.
const taken = ['공부왕'];
let member: Member = { id: 1, username: 'study01', email: 'study@example.com', nickname: '열공러' };

function wait() { return new Promise(resolve => setTimeout(resolve, 300)); }

export const previewGateway: MypageGateway = {
  async me() { await wait(); return { ...member }; },
  async changeNickname(nickname) {
    await wait();
    const value = nickname.trim();
    if (taken.some(name => name.toLowerCase() === value.toLowerCase())) {
      throw { status: 409, fields: { nickname: '이미 사용 중인 닉네임입니다' } };
    }
    member = { ...member, nickname: value };
    return { ...member };
  },
  // 미리보기에서는 비밀번호 'password1'만 맞는 것으로 본다
  async withdraw(password) {
    await wait();
    if (password !== 'password1') throw { status: 400, fields: { password: '비밀번호가 맞지 않습니다.' } };
  },
};
