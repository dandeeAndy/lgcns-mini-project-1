import { request } from "./client";

export type AvailabilityField = "username" | "email" | "nickname";

export function checkAvailability(field: AvailabilityField, value: string, signal?: AbortSignal) {
  return request<{ available: boolean }>("auth/check-" + field, {
    method: "POST", body: { [field]: value }, signal,
  });
}

export function withdraw(password: string) {
  return request<void>("members/me/withdraw", { method: "POST", body: { password } });
}

export function login(credentials: { username: string; password: string }) {
  return request<{ nickname?: string }>("auth/login", { method: "POST", body: credentials });
}

export function signup(values: { username: string; email: string; nickname: string; password: string }) {
  return request<{ id: number; username: string; nickname: string }>("auth/signup", { method: "POST", body: values });
}

export function getMember(signal?: AbortSignal) {
  return request<{ id: number; username: string; email: string; nickname: string }>("members/me", { signal });
}

export function updateNickname(nickname: string) {
  return request<{ id: number; username: string; email: string; nickname: string }>("members/me/nickname", {
    method: "PATCH", body: { nickname },
  });
}

export function logout() {
  return request<void>("auth/logout", { method: "POST", body: {} });
}
export function findUsername(email: string) {
  return request<{ maskedUsername: string; maskedEmail: string }>("auth/find-id", { method: "POST", body: { email } });
}

export function requestReset(email: string) {
  return request("auth/password-reset/request", { method: "POST", body: { email } });
}

export function confirmReset(resetKey: string, newPassword: string) {
  return request<void>("auth/password-reset/confirm", { method: "POST", body: { resetKey, newPassword, newPasswordConfirm: newPassword } });
}
