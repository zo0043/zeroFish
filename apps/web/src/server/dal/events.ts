type EventListResponse = {
  items: Array<{
    id: string;
    title: string;
    kind: string;
    status: string;
    severity: string;
    uncertainty_level: string;
    primary_region: string | null;
    primary_asset_class: string | null;
    updated_at: string;
  }>;
};

export type HomeEventItem = {
  id: string;
  title: string;
  kind: string;
  status: string;
  severity: string;
  uncertaintyLevel: string;
  primaryRegion: string | null;
  primaryAssetClass: string | null;
  updatedAt: string;
};

export type HomeEventFeed = {
  items: HomeEventItem[];
  error: string | null;
};

type ListHomeEventsOptions = {
  fetchImpl?: typeof fetch;
  baseUrl?: string;
  limit?: number;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function normalizeItems(payload: EventListResponse): HomeEventItem[] {
  return payload.items.map((item) => ({
    id: item.id,
    title: item.title,
    kind: item.kind,
    status: item.status,
    severity: item.severity,
    uncertaintyLevel: item.uncertainty_level,
    primaryRegion: item.primary_region,
    primaryAssetClass: item.primary_asset_class,
    updatedAt: item.updated_at,
  }));
}

export async function listHomeEvents({
  fetchImpl = fetch,
  baseUrl,
  limit = 6,
}: ListHomeEventsOptions = {}): Promise<HomeEventFeed> {
  const url = new URL("/api/v1/events", resolveApiBaseUrl(baseUrl));
  url.searchParams.set("limit", String(limit));

  try {
    const response = await fetchImpl(url.toString(), {
      cache: "no-store",
      headers: {
        Accept: "application/json",
      },
    });

    if (!response.ok) {
      return {
        items: [],
        error: "Live event feed is temporarily unavailable.",
      };
    }

    const payload = (await response.json()) as EventListResponse;
    return {
      items: normalizeItems(payload),
      error: null,
    };
  } catch {
    return {
      items: [],
      error: "Live event feed is temporarily unavailable.",
    };
  }
}
