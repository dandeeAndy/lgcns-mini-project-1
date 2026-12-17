import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "TIL 학습 도우미", template: "%s | TIL 학습 도우미" },
  description: "내 TIL을 바탕으로 복습하는 학습 도우미",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="ko"><body>{children}</body></html>;
}
