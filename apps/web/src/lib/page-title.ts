export const ACCESS_DENIED_TITLE = "Access denied";
export const DEFAULT_MAX_TITLE_SEGMENT_LENGTH = 60;

export type FormatPageTitleOptions = {
  entity?: string | null;
  context?: string | null;
  fallback: string;
  maxEntityLength?: number;
};

export function normalizeTitleSegment(
  value: string | null | undefined,
  maxLength: number = DEFAULT_MAX_TITLE_SEGMENT_LENGTH,
): string | null {
  if (typeof value !== "string") {
    return null;
  }

  const normalized = value.trim().replace(/\s+/g, " ");
  if (!normalized) {
    return null;
  }

  if (maxLength <= 0) {
    return "";
  }

  if (normalized.length <= maxLength) {
    return normalized;
  }

  if (maxLength === 1) {
    return "…";
  }

  const truncated = normalized.slice(0, maxLength - 1).trimEnd();
  return `${truncated}…`;
}

export function formatKindLabel(
  kind: string | null | undefined,
  maxLength: number = DEFAULT_MAX_TITLE_SEGMENT_LENGTH,
): string | null {
  if (typeof kind !== "string") {
    return null;
  }

  const replaced = kind.replaceAll("_", " ").trim().replace(/\s+/g, " ");
  if (!replaced) {
    return null;
  }

  const sentenceCased = replaced.charAt(0).toUpperCase() + replaced.slice(1);
  return normalizeTitleSegment(sentenceCased, maxLength);
}

export function formatPageTitle({
  entity,
  context,
  fallback,
  maxEntityLength = DEFAULT_MAX_TITLE_SEGMENT_LENGTH,
}: FormatPageTitleOptions): string {
  const normalizedFallback = normalizeTitleSegment(fallback, Number.POSITIVE_INFINITY) ?? "zeroFish";
  const normalizedContext = normalizeTitleSegment(context, Number.POSITIVE_INFINITY);
  const normalizedEntity = normalizeTitleSegment(entity, maxEntityLength);

  if (normalizedEntity && normalizedContext) {
    if (normalizedEntity.toLowerCase() === normalizedContext.toLowerCase()) {
      return normalizedContext;
    }

    return `${normalizedEntity} | ${normalizedContext}`;
  }

  if (normalizedEntity) {
    return normalizedEntity;
  }

  return normalizedContext ?? normalizedFallback;
}
