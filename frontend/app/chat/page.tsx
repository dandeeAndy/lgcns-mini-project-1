import type { Metadata } from "next";
import { ChatScreen } from "@/components/chat/ChatScreen";

export const metadata: Metadata = { title: "학습 튜터", description: "공부하다 궁금했던 개념을 질문해 보세요." };

export default async function ChatPage({ searchParams }: PageProps<"/chat">) {
  const { room } = await searchParams;
  const id = typeof room === "string" ? Number(room) : 0;
  return <ChatScreen initialRoomId={Number.isSafeInteger(id) && id > 0 ? id : null} />;
}
