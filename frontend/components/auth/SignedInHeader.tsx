"use client";

import { usePathname } from "next/navigation";
import { AppHeader } from "@/components/common/AppHeader";
import "@fontsource-variable/inter/wght.css";
import "@fontsource-variable/noto-sans-kr/wght.css";
import "@fontsource-variable/outfit/wght.css";

export function SignedInHeader(props: {
  nickname: string;
  onNewChat?: () => void;
  newChatDisabled?: boolean;
}) {
  const pathname = usePathname();
  const active = pathname === "/chat" ? "chat" : pathname === "/tils/new" ? "write" : "tils";
  return <AppHeader {...props} active={active} />;
}
