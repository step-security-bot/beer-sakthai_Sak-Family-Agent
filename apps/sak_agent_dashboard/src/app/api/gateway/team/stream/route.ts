import { spawn } from "node:child_process";
import { NextRequest } from "next/server";

import {
  SAFE_RUN_ID_RE,
  SAFE_SLUG_RE,
  SAFE_STEP_RE,
  buildDemoDryRunStream,
  findRepoRoot,
  formatSse,
  getGatewayConfig,
  requireOrchestratorAuth,
  sanitizedSubprocessEnv,
  sseHeaders,
} from "@/lib/team-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

interface StreamParams {
  pipeline: string;
  task: string;
  dryRun: boolean;
  resumeRunId: string | null;
  fromStep: string | null;
  demo: boolean;
}

function validateStreamParams(params: StreamParams): Response | null {
  if (params.demo) {
    if (!SAFE_SLUG_RE.test(params.pipeline)) {
      return Response.json(
        { ok: false, error: `Invalid pipeline name '${params.pipeline}'.` },
        { status: 400 },
      );
    }
  } else if (params.resumeRunId) {
    if (!SAFE_RUN_ID_RE.test(params.resumeRunId)) {
      return Response.json(
        { ok: false, error: `Invalid resume_run_id '${params.resumeRunId}'.` },
        { status: 400 },
      );
    }
  } else if (!SAFE_SLUG_RE.test(params.pipeline)) {
    return Response.json(
      { ok: false, error: `Invalid pipeline name '${params.pipeline}'.` },
      { status: 400 },
    );
  }

  if (params.fromStep && !SAFE_STEP_RE.test(params.fromStep)) {
    return Response.json(
      { ok: false, error: `Invalid from_step '${params.fromStep}'.` },
      { status: 400 },
    );
  }

  if (!params.resumeRunId && (!params.task || !params.task.trim())) {
    return Response.json(
      { ok: false, error: "Field 'task' must be a non-empty string." },
      { status: 400 },
    );
  }
  return null;
}

async function handleStreamRequest(request: NextRequest, params: StreamParams): Promise<Response> {
  // Explicit Demo dry-run stays open on Vercel/hosted previews without requiring a secret.
  if (params.demo) {
    const validationErr = validateStreamParams(params);
    if (validationErr) return validationErr;
    if (!params.dryRun) {
      return new Response(
        formatSse("pipeline_error", {
          ok: false,
          error:
            "Live execution is unavailable in Demo mode. Enable Dry-Run ($0.00 preflight) or connect a Runtime Gateway.",
        }),
        { headers: sseHeaders() },
      );
    }
    return buildDemoDryRunStream(params.pipeline, params.task, params.fromStep);
  }

  const authError = requireOrchestratorAuth(request);
  if (authError) return authError;

  const validationErr = validateStreamParams(params);
  if (validationErr) return validationErr;

  const { baseUrl, token } = getGatewayConfig();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "text/event-stream",
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  // Tier 1: Proxy to Runtime Gateway (3s connect timeout cleared once headers arrive; honors client abort)
  const upstreamController = new AbortController();
  const onClientAbort = () => upstreamController.abort();
  if (request.signal.aborted) {
    upstreamController.abort();
  } else {
    request.signal.addEventListener("abort", onClientAbort, { once: true });
  }
  const connectTimer = setTimeout(() => upstreamController.abort(), 3000);

  try {
    const upstreamRes = await fetch(`${baseUrl}/v1/team/pipelines/stream`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        pipeline: params.pipeline,
        task: params.task,
        dry_run: params.dryRun,
        resume_run_id: params.resumeRunId,
        from_step: params.fromStep,
      }),
      cache: "no-store",
      signal: upstreamController.signal,
    });
    clearTimeout(connectTimer);

    if (upstreamRes.ok && upstreamRes.body) {
      return new Response(upstreamRes.body, { headers: sseHeaders() });
    }
    request.signal.removeEventListener("abort", onClientAbort);
  } catch {
    clearTimeout(connectTimer);
    request.signal.removeEventListener("abort", onClientAbort);
    // Gateway offline: cascade to Tier 2 local Python CLI
  }

  // Tier 2: Local Python CLI subprocess fallback (`uv run sakthai team run/resume --stream-events`)
  const repoRoot = await findRepoRoot();
  if (repoRoot) {
    const cliArgs: string[] = params.resumeRunId
      ? [
          "run",
          "sakthai",
          "team",
          "resume",
          "--stream-events",
          ...(params.fromStep ? ["--from-step", params.fromStep] : []),
          ...(params.dryRun ? ["--dry-run"] : []),
          "--",
          params.resumeRunId,
        ]
      : [
          "run",
          "sakthai",
          "team",
          "run",
          "--stream-events",
          ...(params.dryRun ? ["--dry-run"] : []),
          "--",
          params.pipeline,
          params.task,
        ];

    const stream = new ReadableStream({
      start(controller) {
        const encoder = new TextEncoder();
        let streamClosed = false;

        const safeClose = () => {
          if (!streamClosed) {
            streamClosed = true;
            try {
              controller.close();
            } catch {
              // already closed
            }
          }
        };

        const enqueueRaw = (chunk: string) => {
          if (streamClosed) return;
          try {
            controller.enqueue(encoder.encode(chunk));
          } catch {
            // client disconnected
          }
        };

        let child: ReturnType<typeof spawn> | null = null;
        let lineBuffer = "";
        let sawTerminalEvent = false;

        try {
          child = spawn("uv", cliArgs, {
            cwd: repoRoot,
            env: { ...sanitizedSubprocessEnv(), PYTHONUNBUFFERED: "1" },
            shell: false,
          });

          child.stdout?.on("data", (chunk: Buffer) => {
            lineBuffer += chunk.toString("utf-8");
            const lines = lineBuffer.split("\n");
            lineBuffer = lines.pop() ?? "";
            for (const rawLine of lines) {
              const trimmed = rawLine.trim();
              if (!trimmed) continue;
              try {
                const parsed = JSON.parse(trimmed) as { event?: string };
                const evName = parsed.event || "message";
                if (evName === "pipeline_complete" || evName === "pipeline_error") {
                  sawTerminalEvent = true;
                }
                enqueueRaw(formatSse(evName, parsed));
              } catch {
                // ignore non-JSON diagnostic noise
              }
            }
          });

          let stderrBuf = "";
          child.stderr?.on("data", (chunk: Buffer) => {
            stderrBuf += chunk.toString("utf-8");
          });

          child.on("error", (err: Error) => {
            if (!sawTerminalEvent) {
              sawTerminalEvent = true;
              enqueueRaw(formatSse("pipeline_error", { ok: false, error: err.message }));
            }
            safeClose();
          });

          child.on("close", (code: number | null, signal: string | null) => {
            if (lineBuffer.trim()) {
              try {
                const parsed = JSON.parse(lineBuffer.trim()) as { event?: string };
                const evName = parsed.event || "message";
                if (evName === "pipeline_complete" || evName === "pipeline_error") {
                  sawTerminalEvent = true;
                }
                enqueueRaw(formatSse(evName, parsed));
              } catch {
                // ignore trailing noise
              }
            }
            if (!sawTerminalEvent && (signal || (code !== null && code !== 0))) {
              enqueueRaw(
                formatSse("pipeline_error", {
                  ok: false,
                  error:
                    stderrBuf.trim() ||
                    (signal
                      ? `Team runner terminated by ${signal}`
                      : `Team runner exited with code ${code}`),
                }),
              );
            }
            enqueueRaw(formatSse("done", "[DONE]"));
            safeClose();
          });
        } catch (err: unknown) {
          const message = err instanceof Error ? err.message : String(err);
          enqueueRaw(formatSse("pipeline_error", { ok: false, error: message }));
          safeClose();
        }

        request.signal.addEventListener("abort", () => {
          if (child && !child.killed) {
            try {
              child.kill("SIGTERM");
            } catch {
              // ignore
            }
          }
          safeClose();
        });
      },
    });

    return new Response(stream, { headers: sseHeaders() });
  }

  // Tier 3: Hosted/Vercel fallback without local monorepo
  if (params.dryRun) {
    return buildDemoDryRunStream(params.pipeline, params.task, params.fromStep);
  }

  return new Response(
    formatSse("pipeline_error", {
      ok: false,
      error:
        "Runtime Gateway is offline and no local Python CLI is present. Enable Dry-Run ($0.00 preflight) or configure SAKTHAI_GATEWAY_URL.",
    }),
    { headers: sseHeaders() },
  );
}

export async function GET(request: NextRequest) {
  const sp = request.nextUrl.searchParams;
  const params: StreamParams = {
    pipeline: (sp.get("pipeline") || "code-review").trim(),
    task: (sp.get("task") || "Audit repository").trim(),
    dryRun: sp.get("dry_run") === "true" || sp.get("dry_run") === "1",
    resumeRunId: sp.get("resume_run_id")?.trim() || null,
    fromStep: sp.get("from_step")?.trim() || null,
    demo: sp.get("demo") === "true" || sp.get("demo") === "1",
  };
  return handleStreamRequest(request, params);
}

export async function POST(request: NextRequest) {
  let body: Record<string, unknown>;
  try {
    body = (await request.json()) as Record<string, unknown>;
  } catch {
    return Response.json({ ok: false, error: "Invalid JSON request body." }, { status: 400 });
  }

  const params: StreamParams = {
    pipeline: typeof body.pipeline === "string" ? body.pipeline.trim() : "",
    task: typeof body.task === "string" ? body.task.trim() : "",
    dryRun: body.dry_run !== undefined ? Boolean(body.dry_run) : false,
    resumeRunId:
      typeof body.resume_run_id === "string" && body.resume_run_id.trim()
        ? body.resume_run_id.trim()
        : null,
    fromStep:
      typeof body.from_step === "string" && body.from_step.trim() ? body.from_step.trim() : null,
    demo: Boolean(body.demo),
  };
  return handleStreamRequest(request, params);
}
