import { cookies } from "next/headers";
import { NextResponse } from "next/server";

export const SESSION_COOKIE = "til_session";
const noStore = { "Cache-Control": "no-store" };

function fetchSpring(path: string, options: RequestInit = {}) {
  const baseUrl = process.env.BACKEND_API_URL ?? "http://localhost:8080";
  return fetch(new URL(path, baseUrl), {
    ...options,
    cache: "no-store",
    redirect: "error",
    signal: options.signal ?? AbortSignal.timeout(10000),
  });
}

export async function getSessionNickname(): Promise<string | null> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return null;

  try {
    const response = await fetchSpring("/api/members/me", {
      headers: { Accept: "application/json", Authorization: "Bearer " + token },
    });
    if (!response.ok) return null;
    const json = await response.json();
    const member = json?.success === true ? json.data : json;
    return json?.success !== false && typeof member?.nickname === "string" ? member.nickname : null;
  } catch {
    return null;
  }
}

export async function hasActiveSession() {
  return (await getSessionNickname()) !== null;
}

export function apiFailure(status: number, message: string) {
  return NextResponse.json({ success: false, error: { message } }, { status, headers: noStore });
}

export async function forward(request: Request, path: string, authenticated: boolean, existenceOnly = false) {
  const jar = await cookies();
  const token = authenticated ? jar.get(SESSION_COOKIE)?.value : undefined;
  if (authenticated && !token) return apiFailure(401, "로그인이 필요해요.");

  const method = existenceOnly ? "GET" : request.method;
  const headers = new Headers({ Accept: "application/json" });
  if (token) headers.set("Authorization", "Bearer " + token);

  let body: string | undefined;
  if (method === "POST" || method === "PUT" || method === "PATCH") {
    if (!request.headers.get("content-type")?.toLowerCase().startsWith("application/json")) {
      return apiFailure(415, "JSON 요청이 필요해요.");
    }
    body = await request.text();
    headers.set("Content-Type", "application/json");
  }

  const query = method === "GET" ? new URL(request.url).search : "";
  let upstream: Response;
  try {
    if (path === "/api/chat") headers.set("Accept", "text/event-stream");
    upstream = await fetchSpring(path + query, { method, headers, body, signal: path === "/api/chat" ? request.signal : undefined });
  } catch {
    return apiFailure(502, "백엔드에 연결하지 못했어요.");
  }

  if (authenticated && upstream.status === 401) jar.delete(SESSION_COOKIE);
  if (path === "/api/members/me/withdraw" && upstream.ok) jar.delete(SESSION_COOKIE);
  if (existenceOnly) {
    if (upstream.status === 404) {
      const failure = await upstream.json().catch(() => undefined);
      return new Response(null, { status: failure?.code === "TIL_NOT_FOUND" ? 404 : 502, headers: noStore });
    }
    await upstream.body?.cancel();
    return new Response(null, { status: upstream.status, headers: noStore });
  }
  if (upstream.status === 204) return new Response(null, { status: 204, headers: noStore });
  if (path === "/api/chat" && upstream.ok && upstream.headers.get("content-type")?.toLowerCase().includes("text/event-stream")) {
    return new Response(upstream.body, {
      status: upstream.status,
      headers: { ...noStore, "Content-Type": "text/event-stream; charset=utf-8", "X-Accel-Buffering": "no" },
    });
  }

  const json = await upstream.json().catch(() => undefined);
  if (path === "/api/auth/login" && upstream.ok && json?.success !== false) {
    const data = json?.success === true ? json.data : json;
    if (typeof data?.accessToken !== "string" || !data.accessToken.trim()) {
      return apiFailure(502, "로그인 응답에 토큰이 없어요.");
    }
    jar.set(SESSION_COOKIE, data.accessToken, {
      httpOnly: true, sameSite: "lax", secure: process.env.NODE_ENV === "production", path: "/",
    });
    return NextResponse.json({ success: true, data: { nickname: data.nickname } }, { headers: noStore });
  }
  if (json === undefined) {
    return apiFailure(upstream.ok ? 502 : upstream.status, "백엔드 응답을 읽지 못했어요.");
  }
  return NextResponse.json(json, { status: upstream.status, headers: noStore });
}

export async function endSession(request: Request) {
  if (request.headers.get("sec-fetch-site") === "cross-site") {
    return apiFailure(403, "허용되지 않은 요청이에요.");
  }
  const jar = await cookies();
  const token = jar.get(SESSION_COOKIE)?.value;
  if (token) {
    try {
      const response = await fetchSpring("/api/auth/logout", {
        method: "POST", headers: { Authorization: "Bearer " + token },
      });
      await response.body?.cancel();
    } catch { /* 백엔드 장애나 만료 여부와 관계없이 로컬 세션은 종료한다. */ }
  }
  jar.delete(SESSION_COOKIE);
  return new Response(null, { status: 204, headers: noStore });
}
