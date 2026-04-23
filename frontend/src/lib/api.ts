export interface AskResponse {
  answer: string;
  query_type: string;
  ticker: string | null;
  data: Record<string, unknown>;
  context_chunks: Array<{
    text: string;
    source: string;
    score: number | null;
  }>;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  query_type?: string;
  ticker?: string | null;
  context_chunks?: AskResponse["context_chunks"];
  data?: Record<string, unknown>;
  timestamp: Date;
  error?: boolean;
}

export async function askQuestion(question: string): Promise<AskResponse> {
  let res: Response;
  try {
    res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
  } catch {
    throw new Error("无法连接到后端服务，请确认 start_backend.bat 已启动并等待其完全就绪。");
  }
  if (!res.ok) {
    const err = await res.json().catch(() => null);
    if (err && err.detail) throw new Error(err.detail);
    throw new Error(`后端服务返回错误（HTTP ${res.status}），请检查后端日志。`);
  }
  return res.json();
}
