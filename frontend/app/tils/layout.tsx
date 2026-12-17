import type { ReactNode } from "react";
import { redirect } from "next/navigation";
import { AuthenticatedTils } from "@/components/auth/AuthenticatedTils";
import { getSessionNickname } from "@/lib/api/server";

export default async function TilsLayout({ children }: { children: ReactNode }) {
  const nickname = await getSessionNickname();
  if (nickname === null) redirect("/login");
  return <AuthenticatedTils nickname={nickname}>{children}</AuthenticatedTils>;
}
