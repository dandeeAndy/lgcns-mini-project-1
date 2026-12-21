"use client";

import { useEffect, useState } from "react";
import { checkAvailability, type AvailabilityField } from "@/lib/api/auth";
import { ApiError, errorText } from "@/lib/api/client";

type Result = { value: string; status: "available" | "taken" | "error"; error?: string };
const labels = { username: "아이디", email: "이메일", nickname: "닉네임" };

export function useAvailability(field: AvailabilityField, value: string, enabled: boolean) {
  const [result, setResult] = useState<Result | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const response = await checkAvailability(field, value, controller.signal);
        if (!controller.signal.aborted) setResult({ value, status: response.available ? "available" : "taken" });
      } catch (failure) {
        if (controller.signal.aborted) return;
        const error = failure instanceof ApiError && (failure.status === 502 || failure.status === 503)
          ? "가입 서버의 응답을 받을 수 없어요. 잠시 후 중복 확인을 다시 시도해 주세요."
          : errorText(failure, "중복 확인에 실패했어요. 다시 시도해 주세요.");
        setResult({ value, status: "error", error });
      }
    }, 350);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [field, value, enabled, attempt]);
  const current = enabled && result?.value === value ? result : null;
  return {
    available: current?.status === "available",
    error: current?.status === "taken" ? `이미 사용 중인 ${labels[field]}입니다.` : current?.error,
    hint: enabled ? current?.status === "available" ? "사용할 수 있어요." : current ? undefined : "중복 확인 중…" : undefined,
    failed: current?.status === "error",
    retry: () => { setResult(null); setAttempt(previous => previous + 1); },
  };
}
