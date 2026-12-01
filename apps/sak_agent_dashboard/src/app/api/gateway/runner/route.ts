/**
 * `POST /api/gateway/runner` — Direct subprocess execution engine with streaming SSE.
 *
 * When the standalone Runtime Gateway (:8080) is offline, this route spawns
 * `sakthai run "<task>" --persona <persona>` as a secure child process and streams
 * stdout/stderr lines as Server-Sent Events directly to the dashboard terminal drawer.
 */

import { spawn } from "node:child_process";
import { timingSafeEqual } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const VALID_PERSONAS = new Set([
  "sakthai",
  "sakking",
  "saksee",
  "sakjules",
  "saksit",
  "saktan",
]);

const VALID_PROVIDERS = new Set([
  "anthropic",
  "google",
  "openai",
  "ollama",
  "gateway",
  "huggingface",
]);

interface RunnerRequestBody {
  persona?: string;
  task?: string;
  dryRun?: boolean;
  fast?: boolean;
  stateless?: boolean;
  maxIterations?: number;
  model?: string;
  provider?: string;
}

let cachedRepoRoot: string | null = null;

function tokenMatches(candidate: string, expected: string): boolean {
  const left = Buffer.from(candidate, "utf8");
  const right = Buffer.from(expected, "utf8");
  return left.length === right.length && timingSafeEqual(left, right);
}

function runnerEnvironment(): NodeJS.ProcessEnv {
  const allowed = new Set([
    "HOME",
    "PATH",
    "LANG",
    "LC_ALL",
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

async function findRepoRoot(): Promise<string> {
  if (cachedRepoRoot) return cachedRepoRoot;
  let curr = process.cwd();
  for (let i = 0; i < 5; i++) {
    try {
      await fs.promises.access(path.join(curr, "pyproject.toml"));
      await fs.promises.access(path.join(curr, "personas"));
      cachedRepoRoot = curr;
      return curr;
    } catch {
      // not at this directory level
    }
    const parent = path.dirname(curr);
    if (parent === curr) break;
    curr = parent;
  }
  cachedRepoRoot = process.cwd();
  return cachedRepoRoot;
}

export async function POST(request: Request): Promise<Response> {
  const authSecret =
    process.env.SAKTHAI_RUNNER_SECRET ||
    process.env.SAKTHAI_RUNNER_TOKEN ||
    process.env.SAKTHAI_API_TOKEN;
  if (!authSecret) {
    return Response.json(
      { error: "Runner authentication is not configured." },
      { status: 503 },
    );
  }
  const authHeader = request.headers.get("authorization") || "";
  const token = authHeader.replace(/^Bearer\s+/i, "").trim();
  if (!tokenMatches(token, authSecret)) {
    return Response.json(
      { error: "Unauthorized: Missing or invalid runner authorization token." },
      { status: 401 },
    );
  }

  let body: RunnerRequestBody;
  try {
    body = (await request.json()) as RunnerRequestBody;
  } catch {
    return Response.json(
      { error: "Invalid JSON request body." },
      { status: 400 }
    );
  }

  const persona = body.persona?.trim().toLowerCase();
  if (!persona || !VALID_PERSONAS.has(persona)) {
    return Response.json(
      {
        error: `Invalid persona '${body.persona}'. Must be one of: ${Array.from(VALID_PERSONAS).join(", ")}`,
      },
      { status: 400 }
    );
  }

  const task = body.task?.trim();
  if (!task || task.length === 0) {
    return Response.json(
      { error: "Task must be a non-empty string." },
      { status: 400 }
    );
  }

  const repoRoot = await findRepoRoot();
  const args: string[] = [
    "run",
    "sakthai",
    "run",
    task,
    "--persona",
    persona,
    "--stream",
    "--verbose",
  ];

  if (body.dryRun) {
    args.push("--dry-run");
  }
  if (body.fast) {
    args.push("--fast");
  }
  if (body.stateless) {
    args.push("--stateless");
  }
  if (
    typeof body.maxIterations === "number" &&
    Number.isInteger(body.maxIterations) &&
    body.maxIterations >= 1 &&
    body.maxIterations <= 50
  ) {
    args.push("--max-iterations", String(body.maxIterations));
  }
  if (
    typeof body.model === "string" &&
    /^[a-zA-Z0-9_\-./:]+$/.test(body.model.trim())
  ) {
    args.push("--model", body.model.trim());
  }
  if (
    typeof body.provider === "string" &&
    VALID_PROVIDERS.has(body.provider.trim().toLowerCase())
  ) {
    args.push("--provider", body.provider.trim().toLowerCase());
  }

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
            // Already closed or detached
          }
        }
      };

      const sendEvent = (eventData: Record<string, unknown>) => {
        if (streamClosed) return;
        try {
          controller.enqueue(
            encoder.encode(`data: ${JSON.stringify(eventData)}\n\n`)
          );
        } catch {
          // Stream controller may be closed if client disconnected
        }
      };

      sendEvent({
        type: "status",
        status: "starting",
        persona,
        dryRun: Boolean(body.dryRun),
        cmd: `uv ${args.join(" ")}`,
        cwd: repoRoot,
        timestamp: new Date().toISOString(),
      });

      let child: ReturnType<typeof spawn> | null = null;
      try {
        child = spawn("uv", args, {
          cwd: repoRoot,
          env: { ...runnerEnvironment(), PYTHONUNBUFFERED: "1" },
          shell: false,
        });

        child.stdout?.on("data", (chunk: Buffer) => {
          sendEvent({
            type: "stdout",
            text: chunk.toString("utf-8"),
          });
        });

        child.stderr?.on("data", (chunk: Buffer) => {
          sendEvent({
            type: "stderr",
            text: chunk.toString("utf-8"),
          });
        });

        child.on("error", (err: Error) => {
          sendEvent({
            type: "error",
            error: err.message,
          });
          sendEvent({
            type: "exit",
            code: 1,
            status: "failed",
            timestamp: new Date().toISOString(),
          });
          safeClose();
        });

        child.on("close", (code: number | null, signal: string | null) => {
          const isAborted = Boolean(signal) || code === 130 || code === 143;
          const exitCode = signal ? null : (code ?? 0);
          sendEvent({
            type: "exit",
            code: exitCode,
            signal: signal ?? null,
            status: isAborted ? "aborted" : (exitCode === 0 ? "success" : "failed"),
            timestamp: new Date().toISOString(),
          });
          safeClose();
        });
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : String(err);
        sendEvent({
          type: "error",
          error: `Failed to spawn process: ${message}`,
        });
        sendEvent({
          type: "exit",
          code: 1,
          status: "failed",
          timestamp: new Date().toISOString(),
        });
        safeClose();
      }

      // Handle client cancellation/abort
      request.signal.addEventListener("abort", () => {
        if (child && !child.killed) {
          try {
            child.kill("SIGTERM");
          } catch {
            // ignore
          }
        }
      });
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream; charset=utf-8",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no",
    },
  });
}
