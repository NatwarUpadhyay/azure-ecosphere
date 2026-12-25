/**
 * Tiny Ecosphere memory client for TypeScript agents (Node 18+, Next.js, etc.).
 * No dependencies: uses global fetch.
 *
 *   const memory = new EcosphereClient({ tenant: "contoso", user: "u_482" });
 *   const turn = await memory.turn("I prefer EUR currency and short answers.");
 *   const hits = await memory.recall("Which currency should I use?");
 */

export type MemoryType = "session" | "profile" | "procedure" | "episode";

export interface MemoryItem {
  id: string;
  tenant_id: string;
  user_id: string;
  type: MemoryType;
  key: string | null;
  content: string;
  confidence: number;
  status: "active" | "superseded" | "deleted" | "expired";
  expires_at: string | null;
  use_count: number;
}

export interface RecallHit {
  item: MemoryItem;
  score: number;
}

export interface TraceStep {
  key: string;
  title: string;
  detail: string;
  status: string;
}

export interface TurnResult {
  session_id: string;
  answer: string;
  steps: TraceStep[];
  remembered: MemoryItem[];
  recalled: RecallHit[];
  forgotten: number;
  rejected: string[];
  answer_source: "deterministic" | "model" | "model_fallback";
  answer_model: string | null;
}

export interface Usage {
  tenant_id: string;
  user_id: string;
  turns_today: number;
  daily_turn_limit: number;
  max_items_per_user: number;
  items_active: number;
  counters: Record<string, number>;
  tenant_counters: Record<string, number>;
}

export class EcosphereError extends Error {
  constructor(
    public readonly status: number,
    public readonly detail: unknown,
  ) {
    super(`${status}: ${typeof detail === "string" ? detail : JSON.stringify(detail)}`);
    this.name = "EcosphereError";
  }
}

export interface EcosphereOptions {
  baseUrl?: string;
  tenant: string;
  user: string;
  fetch?: typeof fetch;
}

export class EcosphereClient {
  private readonly baseUrl: string;
  private readonly headers: Record<string, string>;
  private readonly fetchImpl: typeof fetch;

  constructor(options: EcosphereOptions) {
    this.baseUrl = (options.baseUrl ?? "http://localhost:8000").replace(/\/$/, "");
    this.headers = {
      "Content-Type": "application/json",
      "X-Ecosphere-Tenant": options.tenant,
      "X-Ecosphere-User": options.user,
    };
    this.fetchImpl = options.fetch ?? fetch;
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const response = await this.fetchImpl(`${this.baseUrl}${path}`, {
      ...init,
      headers: { ...this.headers, ...(init.headers ?? {}) },
    });
    const text = await response.text();
    const data: unknown = text ? JSON.parse(text) : null;
    if (!response.ok) {
      const detail = (data as { detail?: unknown } | null)?.detail ?? text;
      throw new EcosphereError(response.status, detail);
    }
    return data as T;
  }

  /** One message through the harness: extract, remember, recall, answer. */
  turn(message: string, sessionId?: string): Promise<TurnResult> {
    return this.request<TurnResult>("/v1/memory/turn", {
      method: "POST",
      body: JSON.stringify({ message, session_id: sessionId }),
    });
  }

  /** Store a memory. A same-type, same-key write supersedes the old item. */
  remember(input: {
    type: MemoryType;
    content: string;
    key?: string;
    confidence?: number;
    ttl_days?: number;
  }): Promise<MemoryItem> {
    return this.request<MemoryItem>("/v1/memory/remember", {
      method: "POST",
      body: JSON.stringify(input),
    });
  }

  /** Ranked memory for a query. Works in a new session with no chat history. */
  async recall(query: string, limit = 5, types?: MemoryType[]): Promise<RecallHit[]> {
    const body = await this.request<{ hits: RecallHit[] }>("/v1/memory/recall", {
      method: "POST",
      body: JSON.stringify({ query, limit, types }),
    });
    return body.hits;
  }

  forget(input: { key?: string; ids?: string[]; everything?: boolean }): Promise<{ deleted: number }> {
    return this.request<{ deleted: number }>("/v1/memory/forget", {
      method: "POST",
      body: JSON.stringify(input),
    });
  }

  /** Every memory and audit event for this user (data access request). */
  exportUser(): Promise<{ tenant_id: string; user_id: string; items: MemoryItem[]; audit: unknown[] }> {
    return this.request("/v1/memory/export");
  }

  usage(): Promise<Usage> {
    return this.request<Usage>("/v1/usage");
  }
}

// Example agent loop:
//
//   const memory = new EcosphereClient({ tenant: "contoso", user: userId });
//   const turn = await memory.turn(userMessage);
//   reply(turn.answer);
//   if (turn.answer_source === "model") metrics.count("model_answers");
