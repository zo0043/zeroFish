import React from "react";
import { redirect } from "next/navigation";

import UnauthorizedView from "@/app/unauthorized";
import AdviceApprovalPanelClient from "@/components/risk/AdviceApprovalPanelClient";
import { routes } from "@/lib/routes";
import { resolveServerSession } from "@/server/auth/__init__";
import { canModifyBranch, canReviewAdvice, canViewAudit } from "@/server/auth/permissions";
import { createExperiment } from "@/server/dal/create-experiment";
import {
  approveAdviceReview,
  getEventWorkbench,
  rejectAdviceReview,
  type AdviceReviewActionResult,
  type WorkbenchBranchTreeViewModel,
} from "@/server/dal/workbench";

type EventWorkbenchPageProps = {
  params: Promise<{ eventId: string }> | { eventId: string };
  searchParams?:
    | Promise<{ experimentError?: string | string[]; experimentField?: string | string[] }>
    | { experimentError?: string | string[]; experimentField?: string | string[] };
};

type ExperimentField = "name" | "branchProbability";

function readSingleQueryParam(value: string | string[] | undefined): string | null {
  const candidate = Array.isArray(value) ? value[0] : value;
  if (typeof candidate !== "string") {
    return null;
  }

  const trimmed = candidate.trim();
  return trimmed ? trimmed : null;
}

function redirectToWorkbenchWithError(eventId: string, error: string, field?: ExperimentField): never {
  const params = new URLSearchParams({ experimentError: error });
  if (field) {
    params.set("experimentField", field);
  }
  redirect(`${routes.eventWorkbench(eventId)}?${params.toString()}`);
}

function formatLabel(value: string) {
  return value.replaceAll("_", " ");
}

function formatPercent(value: number | null) {
  if (value === null) {
    return "Unavailable";
  }

  return `${Math.round(value * 100)}%`;
}

function collectExperimentBranches(branch: WorkbenchBranchTreeViewModel): WorkbenchBranchTreeViewModel[] {
  return branch.children.flatMap((child) => [child, ...collectExperimentBranches(child)]);
}

async function approveAdviceReviewAction(adviceId: string, outputMode: string): Promise<AdviceReviewActionResult> {
  "use server";

  return approveAdviceReview({ adviceId, outputMode });
}

async function rejectAdviceReviewAction(adviceId: string, reason: string): Promise<AdviceReviewActionResult> {
  "use server";

  return rejectAdviceReview({ adviceId, reason });
}

async function launchExperimentAction(eventId: string, versionId: string, primaryBranchId: string, formData: FormData): Promise<void> {
  "use server";

  const name = String(formData.get("name") ?? "").trim();
  const probabilityRaw = String(formData.get("branchProbability") ?? "").trim();
  const branchProbability = probabilityRaw ? Number(probabilityRaw) : null;

  if (!name) {
    redirectToWorkbenchWithError(eventId, "Experiment name is required.", "name");
  }
  if (branchProbability !== null && (Number.isNaN(branchProbability) || branchProbability < 0 || branchProbability > 1)) {
    redirectToWorkbenchWithError(
      eventId,
      "Primary branch probability must be a decimal between 0 and 1.",
      "branchProbability",
    );
  }

  const result = await createExperiment({
    eventId,
    versionId,
    primaryBranchId,
    name,
    branchProbability,
  });

  if (result.operationId) {
    redirect(routes.operationDetail(result.operationId));
  }

  redirectToWorkbenchWithError(eventId, result.error ?? "Unable to launch the experiment right now.");
}

export default async function EventWorkbenchPage({ params, searchParams }: EventWorkbenchPageProps) {
  const { eventId } = await Promise.resolve(params);
  const resolvedSearchParams = searchParams ? await Promise.resolve(searchParams) : {};
  const experimentError = readSingleQueryParam(resolvedSearchParams.experimentError);
  const rawExperimentField = readSingleQueryParam(resolvedSearchParams.experimentField);
  const experimentField: ExperimentField | null =
    rawExperimentField === "name" || rawExperimentField === "branchProbability" ? rawExperimentField : null;
  const session = await resolveServerSession();

  if (!session) {
    return <UnauthorizedView />;
  }

  const feed = await getEventWorkbench({ eventId, session });

  if (!feed.workbench) {
    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Event workbench</p>
            <h1>Workbench unavailable</h1>
            <p className="event-home__alert">{feed.error ?? "Event workbench is temporarily unavailable."}</p>
            <a className="detail-link" href={routes.eventDashboard(eventId)}>
              Return to dashboard
            </a>
          </div>
        </section>
      </main>
    );
  }

  const { workbench } = feed;
  const primaryBranch = workbench.branchTree;
  const reviewAdviceEnabled = canReviewAdvice(session);
  const viewAuditEnabled = canViewAudit(session);
  const launchExperimentEnabled = canModifyBranch(session) && Boolean(primaryBranch.id && workbench.versionId);
  const experimentBranches = collectExperimentBranches(workbench.branchTree).filter((branch) => branch.compareContext);
  const nameHasError = Boolean(experimentError && experimentField === "name");
  const probabilityHasError = Boolean(experimentError && experimentField === "branchProbability");
  const nameDescribedBy =
    experimentError && (!experimentField || experimentField === "name")
      ? "experiment-name-hint experiment-form-error"
      : "experiment-name-hint";
  const probabilityDescribedBy =
    experimentError && (!experimentField || experimentField === "branchProbability")
      ? "experiment-probability-hint experiment-form-error"
      : "experiment-probability-hint";

  return (
    <main className="page-shell page-shell--home">
      <section className="event-detail">
        <div className="event-detail__hero">
          <p className="eyebrow">Event workbench</p>
          <a className="detail-link detail-link--muted" href={routes.eventDashboard(eventId)}>
            Back to dashboard
          </a>
          <h1>{workbench.branchTree.name}</h1>
          <p className="muted">
            Version {workbench.versionId}. Primary branch probability{" "}
            {formatPercent(workbench.branchTree.probability)}.
          </p>
          {viewAuditEnabled ? (
            <a className="detail-link" href={routes.eventAudit(eventId)}>
              Open audit trail
            </a>
          ) : null}
          {experimentBranches.length > 0 ? (
            <div className="operation-links">
              {experimentBranches.map((branch) => (
                <a
                  key={branch.id}
                  className="detail-link"
                  href={routes.eventCompare(eventId, branch.compareContext!.branchId, branch.compareContext!.versionId)}
                >
                  Compare {branch.name}
                </a>
              ))}
            </div>
          ) : null}
        </div>

        {launchExperimentEnabled ? (
          <section className="event-detail__panel">
            <p className="eyebrow">Experiments</p>
            <h2>Run experiment</h2>
            {experimentError ? (
              <p className="event-home__alert" id="experiment-form-error" role="alert" tabIndex={-1}>
                {experimentError}
              </p>
            ) : null}
            <form action={launchExperimentAction.bind(null, eventId, workbench.versionId, primaryBranch.id)} className="event-create__form">
              <div className="event-create__field">
                <label htmlFor="experiment-name">Name</label>
                <input
                  aria-describedby={nameDescribedBy}
                  aria-invalid={nameHasError}
                  id="experiment-name"
                  name="name"
                  placeholder="Dollar squeeze what-if"
                  required
                  type="text"
                />
                <p className="muted event-create__hint" id="experiment-name-hint">
                  Required. Enter a name for this experiment.
                </p>
              </div>
              <div className="event-create__field">
                <label htmlFor="experiment-probability">Primary branch probability</label>
                <input
                  aria-describedby={probabilityDescribedBy}
                  aria-invalid={probabilityHasError}
                  defaultValue={primaryBranch.probability ?? ""}
                  id="experiment-probability"
                  max="1"
                  min="0"
                  name="branchProbability"
                  step="0.01"
                  type="number"
                />
                <p className="muted event-create__hint" id="experiment-probability-hint">
                  Optional. Enter a decimal between 0 and 1 in increments of 0.01.
                </p>
              </div>
              <button className="primary-button" type="submit">Run experiment</button>
            </form>
          </section>
        ) : null}

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Group matrix</p>
            <h2>Reaction grid</h2>
            <div className="workbench-matrix">
              {workbench.groupMatrix.map((row) => (
                <article className="workbench-matrix__row" key={row.groupCode}>
                  <h3>{row.groupCode}</h3>
                  <p className="muted">{row.groupState ?? "Unknown state"}</p>
                  <dl className="event-card__meta">
                    <div>
                      <dt>T1D</dt>
                      <dd>{row.T1D ?? "None"}</dd>
                    </div>
                    <div>
                      <dt>T1M</dt>
                      <dd>{row.T1M ?? "None"}</dd>
                    </div>
                  </dl>
                </article>
              ))}
            </div>
          </article>

          <article className="event-detail__panel">
            <p className="eyebrow">Pricing state</p>
            <h2>{workbench.pricingState ? formatLabel(workbench.pricingState.state) : "Unavailable"}</h2>
            <dl className="event-card__meta">
              <div>
                <dt>Squeeze risk</dt>
                <dd>{workbench.pricingState?.squeezeRiskScore ?? "Unavailable"}</dd>
              </div>
              <div>
                <dt>Liquidity fragility</dt>
                <dd>{workbench.pricingState?.liquidityFragilityScore ?? "Unavailable"}</dd>
              </div>
            </dl>
          </article>
        </section>

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Heatmap</p>
            <h2>Market impact priorities</h2>
            <div className="workbench-heatmap">
              {workbench.heatmap.map((item) => (
                <article className="event-evidence-item" key={`${item.assetKey}-${item.horizon}`}>
                  <h3>{item.assetKey}</h3>
                  <p className="muted">
                    {item.horizon} horizon, direction {formatLabel(item.priceDirection)}
                  </p>
                </article>
              ))}
            </div>
          </article>

          <article className="event-detail__panel">
            <p className="eyebrow">Narratives</p>
            <h2>Narrative competition</h2>
            <div className="workbench-heatmap">
              {workbench.narratives.map((item) => (
                <article className="event-evidence-item" key={item.id}>
                  <h3>{item.label}</h3>
                  <p className="muted">{formatLabel(item.clusterKind)}</p>
                  <dl className="event-card__meta">
                    <div>
                      <dt>Prominence</dt>
                      <dd>{item.prominenceScore}</dd>
                    </div>
                    <div>
                      <dt>Velocity</dt>
                      <dd>{item.velocityScore}</dd>
                    </div>
                    <div>
                      <dt>Source diversity</dt>
                      <dd>{item.sourceDiversityScore}</dd>
                    </div>
                    <div>
                      <dt>Risk flag</dt>
                      <dd>{formatLabel(item.riskFlag)}</dd>
                    </div>
                  </dl>
                </article>
              ))}
            </div>
          </article>

          <article className="event-detail__panel">
            <p className="eyebrow">Advice</p>
            <h2>Current recommendations</h2>
            <div className="workbench-advice">
              {workbench.adviceSummary.map((item) => (
                <article className="event-evidence-item" key={item.id}>
                  <div className="event-card__badges">
                    <span className="event-pill event-pill--ghost">{formatLabel(item.type)}</span>
                    <span className="event-pill event-pill--ghost">{formatLabel(item.reviewStatus)}</span>
                  </div>
                  <h3>{item.title}</h3>
                  <p className="muted">Confidence {Math.round(item.confidence * 100)}%</p>
                  {reviewAdviceEnabled && item.outputMode ? (
                    <AdviceApprovalPanelClient
                      adviceId={item.id}
                      reviewStatus={item.reviewStatus}
                      reviewedBy={item.reviewedBy}
                      reviewedAt={item.reviewedAt}
                      approveAction={approveAdviceReviewAction.bind(null, item.id, item.outputMode)}
                      rejectAction={rejectAdviceReviewAction.bind(null, item.id)}
                    />
                  ) : null}
                </article>
              ))}
            </div>
          </article>
        </section>
      </section>
    </main>
  );
}
