import { request } from "./client";

export function login(credentials: { email: string; password: string }) {
  return request<{ nickname?: string }>("auth/login", { method: "POST", body: credentials });
}

export function signup(values: { email: string; nickname: string; password: string }) {
  return request<{ id: number; nickname: string }>("auth/signup", { method: "POST", body: values });
}

export function getMember(signal?: AbortSignal) {
  return request<{ nickname: string }>("members/me", { signal });
}

export function logout() {
  return request<void>("auth/logout", { method: "POST", body: {} });
}
