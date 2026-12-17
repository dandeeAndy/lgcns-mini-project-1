import { apiFailure, endSession, forward } from "@/lib/api/server";

type Context = { params: Promise<{ path: string[] }> };

export async function GET(request: Request, context: Context) {
  const path = (await context.params).path.join("/");
  if (path === "chat/messages" || path === "members/me") {
    return forward(request, "/api/" + path, true);
  }
  return apiFailure(404, "요청한 API가 없어요.");
}

export async function POST(request: Request, context: Context) {
  const path = (await context.params).path.join("/");
  if (path === "auth/login" || path === "auth/signup") {
    return forward(request, "/api/" + path, false);
  }
  if (path === "auth/logout") return endSession(request);
  if (path === "chat") return forward(request, "/api/chat", true);
  return apiFailure(404, "요청한 API가 없어요.");
}

export async function HEAD(request: Request, context: Context) {
  const [resource, id, ...rest] = (await context.params).path;
  if (resource !== "tils" || rest.length || !id || !/^[1-9]\d*$/.test(id)) {
    return new Response(null, { status: 404 });
  }
  return forward(request, "/api/tils/" + id, true, true);
}
