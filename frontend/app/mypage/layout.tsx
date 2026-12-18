import type { ReactNode } from "react";
import { redirect } from "next/navigation";
import { AuthenticatedMypage } from "@/components/mypage/AuthenticatedMypage";
import { getSessionNickname } from "@/lib/api/server";

export default async function MypageLayout({ children }: { children: ReactNode }) {
  // TIL 화면처럼 서버에서 닉네임을 먼저 알아 와서, 헤더가 처음부터 내 닉네임을 보여 주게 한다
  const nickname = await getSessionNickname();
  if (nickname === null) redirect("/login");
  return <AuthenticatedMypage nickname={nickname}>{children}</AuthenticatedMypage>;
}
