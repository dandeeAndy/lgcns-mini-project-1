import { request } from "./client";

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
