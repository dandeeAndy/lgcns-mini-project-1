import type { Metadata } from "next";
import { ChatScreen } from "@/components/chat/ChatScreen";

export const metadata: Metadata = { title: "학습 튜터" };

export default function ChatPage() {
  return <ChatScreen />;
}
