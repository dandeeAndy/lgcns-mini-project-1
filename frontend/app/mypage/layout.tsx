import type { ReactNode } from "react";
import { redirect } from "next/navigation";
import { AuthenticatedMypage } from "@/components/mypage/AuthenticatedMypage";
import { hasActiveSession } from "@/lib/api/server";

export default async function MypageLayout({ children }: { children: ReactNode }) {
  if (!(await hasActiveSession())) redirect("/login");
  return <AuthenticatedMypage>{children}</AuthenticatedMypage>;
}
