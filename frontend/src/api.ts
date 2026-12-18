import type {
  Brand,
  CompareResponse,
  DecisionRequest,
  DecisionResponse,
  ExperimentStartResponse,
  ExperimentStatusResponse,
  Follower,
  InboxComment,
  InboxResponse,
  LedgerStatsResponse,
  MemorySearchResponse,
  VoiceLessonsResponse,
  VoiceStatsResponse,
} from "./types";

const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (typeof data?.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data?.detail)) {
        message = data.detail.map((d: { msg?: string }) => d.msg || JSON.stringify(d)).join("; ");
      }
    } catch {
      const text = await response.text().catch(() => "");
      if (text) message = text;
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export function fetchBrands(): Promise<Brand[]> {
  return requestJson<Brand[]>("/brands");
}

export function fetchFollowers(brandId: string): Promise<Follower[]> {
  return requestJson<Follower[]>(`/brands/${encodeURIComponent(brandId)}/followers`);
}

export function fetchInbox(brandId: string): Promise<InboxResponse> {
  return requestJson<InboxResponse>(`/brands/${encodeURIComponent(brandId)}/inbox`);
}

export function createComment(
  brandId: string,
  payload: { follower_handle: string; text: string; platform: string }
): Promise<InboxComment> {
  return requestJson<InboxComment>(`/brands/${encodeURIComponent(brandId)}/comments`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function compareCommentDrafts(commentId: string): Promise<CompareResponse> {
  return requestJson<CompareResponse>(`/comments/${encodeURIComponent(commentId)}/compare`, {
    method: "POST",
  });
}

export function submitDraftDecision(
  draftId: number,
  payload: DecisionRequest
): Promise<DecisionResponse> {
  return requestJson<DecisionResponse>(`/drafts/${draftId}/decision`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchLedgerStats(brandId: string): Promise<LedgerStatsResponse> {
  return requestJson<LedgerStatsResponse>(`/brands/${encodeURIComponent(brandId)}/ledger/stats`);
}

export function searchBrandMemory(brandId: string, query: string): Promise<MemorySearchResponse> {
  const params = new URLSearchParams({ q: query });
  return requestJson<MemorySearchResponse>(
    `/brands/${encodeURIComponent(brandId)}/memory/search?${params.toString()}`
  );
}

export function resetDemoData(): Promise<{ status: string; method: string }> {
  return requestJson<{ status: string; method: string }>("/dev/demo-reset", {
    method: "POST",
    body: JSON.stringify({ confirm: true }),
  });
}

export function startExperiment(
  brandId: string,
  options: { quick_mode?: boolean } = {}
): Promise<ExperimentStartResponse> {
  return requestJson<ExperimentStartResponse>(
    `/brands/${encodeURIComponent(brandId)}/experiment/start`,
    {
      method: "POST",
      body: JSON.stringify(options),
    }
  );
}

export function fetchExperimentStatus(runId: string): Promise<ExperimentStatusResponse> {
  return requestJson<ExperimentStatusResponse>(`/experiment/${encodeURIComponent(runId)}`);
}

export async function fetchLatestExperiment(
  brandId: string
): Promise<ExperimentStatusResponse | null> {
  const params = new URLSearchParams({ brand_id: brandId });
  const response = await fetch(`${API_BASE_URL}/experiment/latest?${params.toString()}`, {
    headers: { "Content-Type": "application/json" },
  });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Request failed (${response.status})`);
  }
  return (await response.json()) as ExperimentStatusResponse;
}

export function fetchVoiceStats(brandId: string): Promise<VoiceStatsResponse> {
  return requestJson<VoiceStatsResponse>(`/brands/${encodeURIComponent(brandId)}/voice/stats`);
}

export function fetchVoiceLessons(brandId: string): Promise<VoiceLessonsResponse> {
  return requestJson<VoiceLessonsResponse>(`/brands/${encodeURIComponent(brandId)}/voice/lessons`);
}
