import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { AuthForm } from "@/components/auth/AuthForm";
import { hasActiveSession } from "@/lib/api/server";

export const metadata: Metadata = { title: "로그인" };

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ registered?: string; expired?: string }>;
}) {
  if (await hasActiveSession()) redirect("/tils");

  const { registered, expired } = await searchParams;
  const notice = expired === "1"
    ? "로그인이 끝났어요. 다시 로그인해 주세요."
    : registered === "1" ? "가입했어요. 로그인해 주세요" : undefined;

  return <AuthForm mode="login" notice={notice} />;
}
