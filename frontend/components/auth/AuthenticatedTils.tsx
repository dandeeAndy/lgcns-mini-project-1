"use client";

import type { ReactNode } from "react";
import { TilProvider } from "@/components/til/TilProvider";
import { TilShell } from "@/components/til/TilShell";
import { tilGateway } from "@/lib/api/tils";

export function AuthenticatedTils({ nickname, children }: { nickname: string; children: ReactNode }) {
  return <TilProvider api={tilGateway} nickname={nickname}>
    <TilShell>{children}</TilShell>
  </TilProvider>;
}
