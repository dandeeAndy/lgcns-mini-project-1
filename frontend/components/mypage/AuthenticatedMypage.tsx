"use client";

import { useState, type ReactNode } from "react";
import { getMember, logout, updateNickname } from "@/lib/api/auth";
import { errorText, request } from "@/lib/api/client";
import { MypageProvider } from "./MypageProvider";
import { MypageShell } from "./MypageShell";
import type { MypageGateway } from "./types";

// FE1의 lib/api/auth 함수로 실제 서버와 연결한다 (AuthenticatedTils와 같은 방식)
const mypageGateway: MypageGateway = {
  me: () => getMember(),
  changeNickname: nickname => updateNickname(nickname),
  withdraw: password => request<void>("members/me/withdraw", { method: "POST", body: { password } }),
};

// 탈퇴가 끝나면 서버에는 회원이 없으므로, 프록시의 로그아웃으로 로그인 쿠키만 지우고 로그인 화면으로 보낸다
async function afterWithdraw() {
  try { await logout(); } catch { /* 쿠키 삭제에 실패해도 회원이 없어 다시 로그인해야 한다 */ }
  window.location.replace("/login");
}

export function AuthenticatedMypage({ nickname, children }: { nickname: string; children: ReactNode }) {
  const [error, setError] = useState("");
  const [loggingOut, setLoggingOut] = useState(false);
  async function signOut() {
    if (loggingOut) return;
    setLoggingOut(true);
    setError("");
    try {
      await logout();
      window.location.replace("/login");
    } catch (failure) {
      setError(errorText(failure, "로그아웃하지 못했어요. 다시 시도해 주세요."));
      setLoggingOut(false);
    }
  }
  return <MypageProvider api={mypageGateway} onLogout={signOut} onWithdrawn={afterWithdraw}>
    <MypageShell initialNickname={nickname}>{error && <p role="alert">{error}</p>}{children}</MypageShell>
  </MypageProvider>;
}
