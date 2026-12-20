import { apiFailure, endSession, forward } from "@/lib/api/server";

type Context = { params: Promise<{ path: string[] }> };

export async function GET(request: Request, context: Context) {
  const path = (await context.params).path.join("/");
  if (["chat/messages", "chat/rooms", "members/me", "categories", "tils"].includes(path) || /^tils\/[1-9]\d*$/.test(path)) {
    return forward(request, "/api/" + path, true);
  }
  return apiFailure(404, "요청한 API가 없어요.");
}

export async function POST(request: Request, context: Context) {
  const path = (await context.params).path.join("/");
  if (["auth/login", "auth/signup", "auth/check-username", "auth/check-email", "auth/check-nickname", "auth/find-id", "auth/password-reset/request", "auth/password-reset/confirm"].includes(path)) {
    return forward(request, "/api/" + path, false);
  }
  if (path === "auth/logout") return endSession(request);
  if (path === "chat") return forward(request, "/api/chat", true);
  if (path === "members/me/withdraw") return forward(request, "/api/members/me/withdraw", true);
  if (path === "tils") return forward(request, "/api/tils", true);
  return apiFailure(404, "요청한 API가 없어요.");
}

export async function PATCH(request: Request, context: Context) {
  const path = (await context.params).path.join("/");
  if (path === "members/me/nickname") return forward(request, "/api/" + path, true);
  return apiFailure(404, "요청한 API가 없어요.");
}

export async function PUT(request: Request, context: Context) {
  const path = (await context.params).path.join("/");
  if (/^tils\/[1-9]\d*$/.test(path)) return forward(request, "/api/" + path, true);
  return apiFailure(404, "요청한 API가 없어요.");
}

export async function DELETE(request: Request, context: Context) {
  const path = (await context.params).path.join("/");
  if (/^tils\/[1-9]\d*$/.test(path)) return forward(request, "/api/" + path, true);
  return apiFailure(404, "요청한 API가 없어요.");
}

export async function HEAD(request: Request, context: Context) {
  const [resource, id, ...rest] = (await context.params).path;
  if (resource !== "tils" || rest.length || !id || !/^[1-9]\d*$/.test(id)) {
    return new Response(null, { status: 404 });
  }
  return forward(request, "/api/tils/" + id, true, true);
}
