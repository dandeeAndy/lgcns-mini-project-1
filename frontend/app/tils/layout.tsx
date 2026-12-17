<<<<<<< HEAD
import type { ReactNode } from "react";
import { redirect } from "next/navigation";
import { SignedInHeader } from "@/components/auth/SignedInHeader";
import { getSessionNickname } from "@/lib/api/server";

export default async function TilsLayout({ children }: { children: ReactNode }) {
  const nickname = await getSessionNickname();
  if (nickname === null) redirect("/login");

  return <>
    <SignedInHeader nickname={nickname} />
    {children}
  </>;
=======
import type { ReactNode } from 'react';
import { TilShell } from '../../components/til/TilShell';

export default function Layout({ children }: { children: ReactNode }) {
  return <TilShell>{children}</TilShell>;
>>>>>>> d151a9dc1cb8623edcb04f698d474bf216ea65dd
}
