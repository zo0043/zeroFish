import type { Metadata } from "next";
import React from "react";

import { submitCancelOperation } from "./actions";
import { PermissionGate } from "@/components/shared/PermissionGate";
import { ACCESS_DENIED_TITLE, formatKindLabel, formatPageTitle } from "@/lib/page-title";
import { routes } from "@/lib/routes";
import { resolveServerSession } from "@/server/auth/__init__";
import UnauthorizedView from "@/app/unauthorized";
import { getOperationStatus } from "@/server/dal/operation";

type OperationStatusPageProps = {
  params: Promise<{ operationId: string }> | { operationId: string };
  searchParams?: Promise<{ error?: string }> | { error?: string };
};

export async function generateMetadata({ params }: OperationStatusPageProps): Promise<Metadata> {
  const { operationId } = await Promise.resolve(params);
  const session = await resolveServerSession();

  if (!session) {
    return {
      title: ACCESS_DENIED_TITLE,
    };
  }

  const feed = await getOperationStatus({ operationId, session });

  return {
    title: formatPageTitle({
      entity: formatKindLabel(feed.operation?.kind),
      context: "Operation status",
      fallback: "Operation status",
    }),
  };
}

function formatLabel(value: string) {
  return value.replaceAll("_", " ");
}

function formatUpdatedAt(value: string) {
  const parsed = new Date(value);

  if (Number.isNaN(parsed.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(parsed);
}

function formatProgress(value: number | null) {
  if (value === null) {
    return "Unavailable";
  }

  return `${value}%`;
}

export default async function OperationStatusPage({ params, searchParams }: OperationStatusPageProps) {
  const { operationId } = await Promise.resolve(params);
  const resolvedSearchParams = await Promise.resolve(searchParams ?? {});
  const session = await resolveServerSession();

  if (!session) {
    return <UnauthorizedView />;
  }

  const feed = await getOperationStatus({ operationId, session });

  if (!feed.operation) {
    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Operation status</p>
            <h1>Status unavailable</h1>
            <p className="event-home__alert">{feed.error ?? "Operation status is temporarily unavailable."}</p>
            <a className="detail-link" href={routes.eventsHome()}>
              Return to live events
            </a>
          </div>
        </section>
      </main>
    );
  }

  const { operation } = feed;
  const eventHref = operation.targetType === "event" ? routes.eventDashboard(operation.targetId) : null;
  const workbenchHref = operation.targetType === "event" ? routes.eventWorkbench(operation.targetId) : null;
  const compareHref = operation.compareContext
    ? routes.eventCompare(operation.compareContext.eventId, operation.compareContext.branchId, operation.compareContext.versionId)
    : null;

  return (
    <main className="page-shell page-shell--home">
      <section className="event-detail">
        <div className="event-detail__hero">
          <p className="eyebrow">Operation status</p>
          <a className="detail-link detail-link--muted" href={routes.eventsHome()}>
            Back to live events
          </a>
          <h1>{formatLabel(operation.kind)}</h1>
          <div className="event-card__badges">
            <span className="event-pill">{formatLabel(operation.status)}</span>
            {operation.stage ? <span className="event-pill event-pill--ghost">{formatLabel(operation.stage)}</span> : null}
          </div>
          <p className="muted">
            Requested by {operation.requestedBy}. Updated {formatUpdatedAt(operation.updatedAt)}.
          </p>
          {resolvedSearchParams.error ? <p className="event-home__alert">{resolvedSearchParams.error}</p> : null}
          {operation.status === "accepted" || operation.status === "running" ? (
            <PermissionGate permission="modifyEvent" session={session}>
              <form action={submitCancelOperation.bind(null, operation.id)}>
                <button className="secondary-button" type="submit">
                  Cancel operation
                </button>
              </form>
            </PermissionGate>
          ) : null}
        </div>

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Runtime</p>
            <h2>Workflow linkage</h2>
            <dl className="event-card__meta">
              <div>
                <dt>Operation ID</dt>
                <dd>{operation.id}</dd>
              </div>
              <div>
                <dt>Workflow ID</dt>
                <dd>{operation.workflowId ?? "Unavailable"}</dd>
              </div>
              <div>
                <dt>Target type</dt>
                <dd>{formatLabel(operation.targetType)}</dd>
              </div>
              <div>
                <dt>Progress</dt>
                <dd>{formatProgress(operation.progress)}</dd>
              </div>
            </dl>
          </article>

          <article className="event-detail__panel">
            <p className="eyebrow">Next step</p>
            <h2>Continue the workflow</h2>
            <div className="operation-links">
              {eventHref ? (
                <>
                  <a className="detail-link" href={eventHref}>
                    Open event dashboard
                  </a>
                  <a className="detail-link" href={workbenchHref ?? eventHref}>
                    Open event workbench
                  </a>
                  {compareHref ? (
                    <a className="detail-link" href={compareHref}>
                      Open experiment compare
                    </a>
                  ) : null}
                </>
              ) : (
                compareHref ? <a className="detail-link" href={compareHref}>Open experiment compare</a> : <p className="muted">This operation is not attached to an event detail flow.</p>
              )}
            </div>
            {operation.errorMessage ? (
              <p className="event-home__alert">{operation.errorMessage}</p>
            ) : null}
          </article>
        </section>
      </section>
    </main>
  );
}
