/**
 * `GET /api/workflows` — agent_workflow run history; `?id=` for one run.
 * `POST /api/workflows` — bulk status update or archive for selected runs.
 */

import type { WorkflowRunDetail, WorkflowsPayload } from "@/lib/contracts.generated";
import { envelope, intParam, resolveSource, respond } from "@/lib/source";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const ALLOWED_STATUSES = new Set([
  "completed",
  "failed",
  "running",
  "pending",
  "skipped",
  "archived",
]);

const SAFE_RUN_ID = /^[A-Za-z0-9_.-]+$/;

export async function GET(request: Request): Promise<Response> {
  const params = new URL(request.url).searchParams;
  const runId = params.get("id");
  // The two branches return different shapes, so the union is spelled out
  // rather than left to inference over the ternary.
  return respond<WorkflowsPayload | WorkflowRunDetail | null>(request, (source) =>
    runId
      ? source.getWorkflow(runId)
      : source.getWorkflows(intParam(params.get("limit"), 100, 1, 500)),
  );
}

export async function POST(request: Request): Promise<Response> {
  let body: { action?: unknown; run_ids?: unknown; status?: unknown };
  try {
    body = (await request.json()) as { action?: unknown; run_ids?: unknown; status?: unknown };
  } catch {
    return Response.json(
      { ok: false, error: "BadRequest", message: "Invalid JSON request body" },
      { status: 400 },
    );
  }

  const action = body.action;
  if (action !== "update_status" && action !== "archive" && action !== "delete") {
    return Response.json(
      {
        ok: false,
        error: "BadRequest",
        message: "Invalid action. Expected 'update_status', 'archive', or 'delete'.",
      },
      { status: 400 },
    );
  }

  if (!Array.isArray(body.run_ids) || body.run_ids.length === 0) {
    return Response.json(
      { ok: false, error: "BadRequest", message: "'run_ids' must be a non-empty array." },
      { status: 400 },
    );
  }

  const runIds: string[] = [];
  for (const rawId of body.run_ids) {
    if (typeof rawId !== "string" || !SAFE_RUN_ID.test(rawId)) {
      return Response.json(
        { ok: false, error: "BadRequest", message: `Invalid run id: ${String(rawId)}` },
        { status: 400 },
      );
    }
    runIds.push(rawId);
  }

  let status: string | undefined;
  if (action === "update_status") {
    const rawStatus = typeof body.status === "string" ? body.status.trim().toLowerCase() : "";
    if (!ALLOWED_STATUSES.has(rawStatus)) {
      return Response.json(
        {
          ok: false,
          error: "BadRequest",
          message: `Invalid status '${String(body.status)}'. Allowed: ${[...ALLOWED_STATUSES].join(", ")}.`,
        },
        { status: 400 },
      );
    }
    status = rawStatus;
  }

  try {
    const source = await resolveSource(request);
    if (!source.mutateWorkflows) {
      return Response.json(
        {
          ok: false,
          error: "Unsupported",
          message: `Bulk workflow mutations are not supported for source '${source.kind}'.`,
        },
        { status: 501 },
      );
    }

    const result = await source.mutateWorkflows({
      action,
      run_ids: runIds,
      status,
    });
    const refreshed = await source.getWorkflows(100);

    return Response.json(
      envelope(
        {
          action,
          ...result,
          runs: refreshed.runs,
        },
        source.kind,
      ),
    );
  } catch (error: unknown) {
    console.error("Bulk workflow mutation failed:", error);
    return Response.json(
      { ok: false, error: "InternalError", message: "Failed to update workflow runs" },
      { status: 500 },
    );
  }
}
