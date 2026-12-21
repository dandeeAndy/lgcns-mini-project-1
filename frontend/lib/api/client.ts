type FieldErrors = Record<string, string>;

type ApiErrorBody = {
  success?: false;
  message?: string;
  errors?: FieldErrors;
  error?: { message?: string; errors?: FieldErrors };
  data?: { errors?: FieldErrors };
};

export class ApiError extends Error {
  constructor(public status: number, message: string, public fields: FieldErrors = {}) {
    super(message);
  }
}

export async function request<T>(
  path: string,
  options: { method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"; body?: object; signal?: AbortSignal } = {},
): Promise<T> {
  const { method = "GET", body, signal } = options;
  let response;

  try {
    response = await fetch("/api/" + path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal,
      cache: "no-store",
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(0, "서버에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.");
  }

  const json = response.status === 204 ? undefined : await response.json().catch(() => undefined);
  if (response.status === 401 && !path.startsWith("auth/") && typeof window !== "undefined") {
    window.location.replace("/login?expired=1");
  }
  if (!response.ok || json?.success === false) {
    const failure = json as ApiErrorBody | undefined;
    const message = failure?.error?.message ?? failure?.message ?? "요청을 처리하지 못했어요.";
    const fields = failure?.data?.errors ?? failure?.error?.errors ?? failure?.errors;
    throw new ApiError(response.ok ? 400 : response.status, message, fields);
  }
  if (response.status !== 204 && json === undefined) {
    throw new ApiError(502, "서버 응답을 읽지 못했어요.");
  }
  return (json?.success === true ? json.data : json) as T;
}

export function errorText(error: unknown, fallback: string) {
  if (error instanceof ApiError) {
    if (error.status === 429) return "요청이 많아요. 잠시 후 다시 시도해 주세요.";
    if (error.status >= 500) return fallback;
    return error.message;
  }
  return fallback;
}
