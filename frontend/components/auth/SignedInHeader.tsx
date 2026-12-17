"use client";

import { usePathname } from "next/navigation";
import { useState } from "react";
import { AppHeader } from "@/components/common/AppHeader";
import { logout } from "@/lib/api/auth";
import { errorText } from "@/lib/api/client";
import "@fontsource-variable/inter/wght.css";
import "@fontsource-variable/noto-sans-kr/wght.css";
import "@fontsource-variable/outfit/wght.css";

export function SignedInHeader(props: {
  nickname: string;
  onNewChat?: () => void;
  newChatDisabled?: boolean;
}) {
  const pathname = usePathname();
  const [loggingOut, setLoggingOut] = useState(false);
  const [error, setError] = useState("");

  async function signOut() {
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

  const active = pathname === "/chat" ? "chat" : pathname === "/tils/new" ? "write" : "tils";
  return <AppHeader {...props} active={active} onLogout={signOut} loggingOut={loggingOut} error={error} />;
}
