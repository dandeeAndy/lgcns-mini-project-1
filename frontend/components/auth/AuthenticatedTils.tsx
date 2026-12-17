"use client";

import { useState, type ReactNode } from "react";
import { TilProvider } from "@/components/til/TilProvider";
import { TilShell } from "@/components/til/TilShell";
import { logout } from "@/lib/api/auth";
import { errorText } from "@/lib/api/client";
import { tilGateway } from "@/lib/api/tils";

export function AuthenticatedTils({ nickname, children }: { nickname: string; children: ReactNode }) {
  const [error, setError] = useState("");
  async function signOut() {
    try {
      await logout();
      window.location.replace("/login");
    } catch (failure) {
      setError(errorText(failure, "로그아웃하지 못했어요. 다시 시도해 주세요."));
    }
  }
  return <TilProvider api={tilGateway} nickname={nickname} onLogout={signOut}>
    <TilShell>{error && <p role="alert">{error}</p>}{children}</TilShell>
  </TilProvider>;
}
