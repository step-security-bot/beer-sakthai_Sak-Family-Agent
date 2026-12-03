import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

import {
  CANONICAL_BUILTIN_PIPELINES,
  type PipelineDefinitionMeta,
} from "@/components/pipelines/types";

export const DEFAULT_GATEWAY_URL = "http://127.0.0.1:8080";
export const SAFE_SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,63}$/;
export const SAFE_STEP_RE = /^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/;
export const SAFE_RUN_ID_RE = /^teamrun-[a-f0-9]{8,16}$/;

export function getGatewayConfig(): { baseUrl: string; token: string } {
  const baseUrl = (
    process.env.SAKTHAI_GATEWAY_URL ||
    process.env.NEXT_PUBLIC_GATEWAY_URL ||
    DEFAULT_GATEWAY_URL
  ).replace(/\/+$/, "");
  const token =
    process.env.SAKTHAI_GATEWAY_TOKEN ||
    process.env.SAKTHAI_API_TOKEN ||
    process.env.SAKTHAI_GATEWAY_BEARER_TOKEN ||
    "";
  return { baseUrl, token };
}

export function tokenMatches(provided: string, expected: string): boolean {
  if (!provided || !expected) return false;
  const a = Buffer.from(provided, "utf-8");
  const b = Buffer.from(expected, "utf-8");
  if (a.length !== b.length) return false;
  return crypto.timingSafeEqual(a, b);
}

/**
 * Fail-closed Bearer token gate matching `/api/gateway/runner/route.ts`.
 * Returns `null` when authorized, or a `Response` (503 or 401) when rejected.
 */
export function requireOrchestratorAuth(request: Request): Response | null {
  const authSecret =
    process.env.SAKTHAI_RUNNER_SECRET ||
    process.env.SAKTHAI_RUNNER_TOKEN ||
    process.env.SAKTHAI_API_TOKEN;
  if (!authSecret) {
    return Response.json(
      { ok: false, error: "Orchestrator authentication is not configured." },
      { status: 503 },
    );
  }
  const authHeader = request.headers.get("authorization") || "";
  const token = authHeader.replace(/^Bearer\s+/i, "").trim();
  if (!tokenMatches(token, authSecret)) {
    return Response.json(
      { ok: false, error: "Unauthorized: Missing or invalid authorization token." },
      { status: 401 },
    );
  }
  return null;
}

export function sanitizedSubprocessEnv(): NodeJS.ProcessEnv {
  const allowed = new Set([
    "PATH",
    "HOME",
    "USER",
    "LANG",
    "LC_ALL",
    "TERM",
    "TMPDIR",
    "VIRTUAL_ENV",
    "PYTHONPATH",
    "PYTHONUNBUFFERED",
    "SAKTHAI_HOME",
    "SAKTHAI_API_URL",
    "SAKTHAI_API_TOKEN",
    "SAKTHAI_GATEWAY_URL",
    "SAKTHAI_GATEWAY_TOKEN",
    "ANTHROPIC_API_KEY",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "HF_TOKEN",
    "OLLAMA_HOST",
  ]);
  return Object.fromEntries(
    Object.entries(process.env).filter(([key]) => allowed.has(key)),
  ) as NodeJS.ProcessEnv;
}

let cachedRepoRoot: string | null | undefined;

export async function findRepoRoot(): Promise<string | null> {
  if (cachedRepoRoot !== undefined) return cachedRepoRoot;
  let curr = process.cwd();
  for (let i = 0; i < 6; i++) {
    try {
      await fs.promises.access(path.join(curr, "pyproject.toml"));
      await fs.promises.access(path.join(curr, "personas"));
      cachedRepoRoot = curr;
      return curr;
    } catch {
      // keep walking up
    }
    const parent = path.dirname(curr);
    if (parent === curr) break;
    curr = parent;
  }
  cachedRepoRoot = null;
  return null;
}

export function resetRepoRootCacheForTests(): void {
  cachedRepoRoot = undefined;
}

export async function runCliJson(
  args: string[],
  stdinPayload?: string,
  timeoutMs = 15000,
): Promise<{ ok: boolean; code: number; stdout: string; stderr: string; parsed?: unknown }> {
  const repoRoot = await findRepoRoot();
  if (!repoRoot) {
    return { ok: false, code: -1, stdout: "", stderr: "Local monorepo checkout not found." };
  }

  return new Promise((resolve) => {
    let stdout = "";
    let stderr = "";
    let settled = false;

    const finish = (code: number) => {
      if (settled) return;
      settled = true;
      let parsed: unknown;
      try {
        parsed = JSON.parse(stdout.trim());
      } catch {
        parsed = undefined;
      }
      resolve({ ok: code === 0, code, stdout, stderr, parsed });
    };

    try {
      const child = spawn("uv", ["run", "sakthai", "team", ...args], {
        cwd: repoRoot,
        env: { ...sanitizedSubprocessEnv(), PYTHONUNBUFFERED: "1" },
        shell: false,
      });

      const timer = setTimeout(() => {
        if (!child.killed) {
          child.kill("SIGTERM");
        }
        finish(124);
      }, timeoutMs);

      child.stdout?.on("data", (chunk: Buffer) => {
        stdout += chunk.toString("utf-8");
      });
      child.stderr?.on("data", (chunk: Buffer) => {
        stderr += chunk.toString("utf-8");
      });
      child.on("error", (err: Error) => {
        clearTimeout(timer);
        stderr += err.message;
        finish(1);
      });
      child.on("close", (code: number | null) => {
        clearTimeout(timer);
        finish(code ?? 1);
      });

      if (stdinPayload !== undefined && child.stdin) {
        child.stdin.end(stdinPayload, "utf-8");
      }
    } catch (err: unknown) {
      stderr = err instanceof Error ? err.message : String(err);
      finish(1);
    }
  });
}

export function sseHeaders(): HeadersInit {
  return {
    "Content-Type": "text/event-stream; charset=utf-8",
    "Cache-Control": "no-cache, no-transform",
    Connection: "keep-alive",
    "X-Accel-Buffering": "no",
  };
}

export function formatSse(event: string, data: unknown): string {
  const serialized = typeof data === "string" ? data : JSON.stringify(data);
  return `event: ${event}\ndata: ${serialized}\n\n`;
}

/**
 * Deterministic `$0.00` Demo/Hosted dry-run SSE stream for Vercel previews
 * when neither Gateway nor local Python CLI is present.
 */
export function buildDemoDryRunStream(
  pipelineName: string,
  task: string,
  fromStep?: string | null,
): Response {
  const defn: PipelineDefinitionMeta | undefined = CANONICAL_BUILTIN_PIPELINES.find(
    (p) => p.name === pipelineName,
  );
  if (!defn) {
    return new Response(
      formatSse("pipeline_error", {
        ok: false,
        error: `Unknown demo pipeline '${pipelineName}'.`,
      }),
      { headers: sseHeaders() },
    );
  }

  const runId = `teamrun-${crypto.randomBytes(5).toString("hex")}`;
  const encoder = new TextEncoder();

  const stream = new ReadableStream({
    start(controller) {
      const push = (event: string, payload: unknown) => {
        controller.enqueue(encoder.encode(formatSse(event, payload)));
      };

      const stages = defn.stages ?? defn.steps.map((s) => [s.name]);
      push("pipeline_start", {
        event: "pipeline_start",
        ok: true,
        run_id: runId,
        pipeline: defn.name,
        description: defn.description,
        task,
        dry_run: true,
        demo: true,
        total_steps: defn.steps.length,
        stages,
        steps: defn.steps,
      });

      let reachedFromStep = !fromStep;
      const stepResults: Array<Record<string, unknown>> = [];

      for (const step of defn.steps) {
        if (!reachedFromStep) {
          if (step.name === fromStep) {
            reachedFromStep = true;
          } else {
            const cachedOutput = `[DEMO CACHED] Reused upstream output for '${step.name}'.`;
            push("step_skipped", {
              event: "step_skipped",
              run_id: runId,
              step_index: step.index,
              step_name: step.name,
              persona: step.persona,
              output_key: step.output_key,
              reason: "cached_from_checkpoint",
              output: cachedOutput,
            });
            stepResults.push({
              index: step.index,
              name: step.name,
              persona: step.persona,
              status: "completed",
              duration_ms: 0,
              tokens: 0,
              output: cachedOutput,
            });
            continue;
          }
        }

        const simOutput = `[DEMO DRY-RUN] Simulated ${step.persona.toUpperCase()} output for '${step.name}' on task: "${task.slice(0, 80)}".`;
        push("step_start", {
          event: "step_start",
          run_id: runId,
          step_index: step.index,
          step_name: step.name,
          persona: step.persona,
          output_key: step.output_key,
          parallel_group: step.parallel_group ?? null,
          depends_on: step.depends_on ?? [],
        });

        for (const word of simOutput.split(" ")) {
          push("step_token", {
            event: "step_token",
            run_id: runId,
            step_index: step.index,
            step_name: step.name,
            token: `${word} `,
          });
        }

        push("step_complete", {
          event: "step_complete",
          run_id: runId,
          step_index: step.index,
          step_name: step.name,
          persona: step.persona,
          output_key: step.output_key,
          status: "completed",
          dispatch_mode: "demo-dry-run",
          duration_ms: 12.5,
          tokens: simOutput.split(" ").length,
          output: simOutput,
        });

        stepResults.push({
          index: step.index,
          name: step.name,
          persona: step.persona,
          status: "completed",
          duration_ms: 12.5,
          tokens: simOutput.split(" ").length,
          output: simOutput,
        });
      }

      const finalOutput =
        stepResults.length > 0 ? String(stepResults[stepResults.length - 1].output ?? "") : "";
      push("pipeline_complete", {
        event: "pipeline_complete",
        ok: true,
        run_id: runId,
        pipeline: defn.name,
        task,
        status: "completed",
        dry_run: true,
        demo: true,
        steps_completed: stepResults.length,
        steps_failed: 0,
        steps: stepResults,
        final_output: finalOutput,
        total_duration_ms: stepResults.length * 12.5,
        total_tokens: stepResults.reduce((acc, s) => acc + Number(s.tokens ?? 0), 0),
      });
      push("done", "[DONE]");
      controller.close();
    },
  });

  return new Response(stream, { headers: sseHeaders() });
}
