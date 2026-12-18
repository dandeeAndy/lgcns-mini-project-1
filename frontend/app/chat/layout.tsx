import "@fontsource-variable/inter/wght.css";
import "@fontsource-variable/noto-sans-kr/wght.css";
import "@fontsource-variable/outfit/wght.css";
import type { ReactNode } from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import styles from "@/components/chat/chat.module.css";
import { SESSION_COOKIE } from "@/lib/api/server";

export default async function ChatLayout({ children }: { children: ReactNode }) {
  if (!(await cookies()).has(SESSION_COOKIE)) redirect("/login");

  return <div className={styles.shell}>{children}</div>;
}
