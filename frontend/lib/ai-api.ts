const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface AIStatus {
  configured: boolean;
  provider: string | null;
}

export async function getAIStatus(): Promise<AIStatus> {
  const res = await fetch(`${API_URL}/api/v1/ai/status`, { cache: "no-store" });
  if (!res.ok) return { configured: false, provider: null };
  return res.json();
}

export async function createConversation(language: "en" | "hi", accessToken: string | null) {
  const res = await fetch(`${API_URL}/api/v1/ai/conversations`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
    body: JSON.stringify({ language }),
  });
  if (!res.ok) throw new Error("Unable to start a conversation.");
  return res.json() as Promise<{ id: string; language: string }>;
}

export interface Citation {
  title: string;
  url: string | null;
  chunk_id: string;
}

export interface AIMessageResponse {
  id: string;
  role: string;
  content: string;
  citations: Citation[];
}

export class AIApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function sendAIMessage(
  conversationId: string,
  content: string,
  accessToken: string | null
): Promise<AIMessageResponse> {
  const res = await fetch(`${API_URL}/api/v1/ai/conversations/${conversationId}/messages`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
    body: JSON.stringify({ content }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new AIApiError(res.status, body.detail ?? "The assistant couldn't respond.");
  }
  return res.json();
}
