import Link from "next/link";
import { redirect } from "next/navigation";
import { Brand } from "@/components/common/Brand";
import { hasActiveSession } from "@/lib/api/server";

export default async function TilsPage() {
  if (!(await hasActiveSession())) redirect("/login");

  return (
    <main style={{ maxWidth: 800, margin: "0 auto", padding: "32px 20px" }}>
      <Brand href="/tils" />
      <h1 style={{ marginTop: 32 }}>내 TIL</h1>
      <p style={{ marginTop: 12 }}>TIL 목록 화면을 준비 중이에요.</p>
      <p style={{ marginTop: 20 }}><Link href="/chat">학습 튜터로 이동</Link></p>
    </main>
  );
}
