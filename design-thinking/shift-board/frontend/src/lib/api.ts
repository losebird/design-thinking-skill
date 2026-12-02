export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export type ChatMessage = { role: "user" | "assistant"; content: string };

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { ...options, headers });
  } catch {
    throw new ApiError("无法连接服务器，请确认后端服务已启动", 0);
  }
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload && (payload.detail || payload.error || payload.message);
    throw new ApiError(typeof detail === "string" ? detail : response.statusText, response.status);
  }
  return payload as T;
}

export const api = {
  health() {
    return request<{ ok: boolean; project: string }>("/health");
  },
  chat(messages: ChatMessage[]) {
    return request<{ message: ChatMessage }>("/agent/chat", {
      method: "POST",
      body: JSON.stringify({ messages }),
    });
  },
};
