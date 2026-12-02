import { EventEmitter } from "node:events";
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

interface MockChild extends EventEmitter {
  stdout: EventEmitter;
  stderr: EventEmitter;
  stdin: { end: ReturnType<typeof vi.fn> };
  killed: boolean;
  kill: ReturnType<typeof vi.fn>;
}

const spawnMock = vi.fn();

vi.mock("node:child_process", () => ({
  spawn: (...args: unknown[]) => spawnMock(...args),
}));

import {
  DELETE as teamDELETE,
  GET as teamGET,
  POST as teamPOST,
} from "@/app/api/gateway/team/route";
import { GET as runsGET } from "@/app/api/gateway/team/runs/route";
import { POST as streamPOST } from "@/app/api/gateway/team/stream/route";

function makeMockChild(): MockChild {
  const child = new EventEmitter() as MockChild;
  child.stdout = new EventEmitter();
  child.stderr = new EventEmitter();
  child.stdin = { end: vi.fn() };
  child.killed = false;
  child.kill = vi.fn(() => {
    child.killed = true;
    return true;
  });
  return child;
}

describe("Fail-Closed Team Orchestrator API Routes", () => {
  const originalFetch = global.fetch;
  const savedEnv = { ...process.env };

  beforeEach(() => {
    spawnMock.mockReset();
    delete process.env.SAKTHAI_RUNNER_SECRET;
    delete process.env.SAKTHAI_RUNNER_TOKEN;
    delete process.env.SAKTHAI_API_TOKEN;
  });

  afterEach(() => {
    global.fetch = originalFetch;
    process.env = { ...savedEnv };
    vi.restoreAllMocks();
  });

  it("fails closed with 503 when auth secret is unset on POST/DELETE/stream/runs", async () => {
    const postReq = new NextRequest("http://localhost:3000/api/gateway/team", {
      method: "POST",
      body: JSON.stringify({ action: "save", pipeline: { name: "x" } }),
    });
    expect((await teamPOST(postReq)).status).toBe(503);

    const delReq = new NextRequest("http://localhost:3000/api/gateway/team?name=custom-flow", {
      method: "DELETE",
    });
    expect((await teamDELETE(delReq)).status).toBe(503);

    const streamReq = new NextRequest("http://localhost:3000/api/gateway/team/stream", {
      method: "POST",
      body: JSON.stringify({ pipeline: "code-review", task: "Audit", dry_run: true }),
    });
    expect((await streamPOST(streamReq)).status).toBe(503);

    const runsReq = new NextRequest("http://localhost:3000/api/gateway/team/runs", {
      method: "GET",
    });
    expect((await runsGET(runsReq)).status).toBe(503);
    expect(spawnMock).not.toHaveBeenCalled();
  });

  it("rejects mismatched Bearer token with 401 without spawning subprocess", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "correct-horse-battery";
    const req = new NextRequest("http://localhost:3000/api/gateway/team/runs", {
      method: "GET",
      headers: { Authorization: "Bearer wrong-token" },
    });

    const res = await runsGET(req);
    expect(res.status).toBe(401);
    expect(spawnMock).not.toHaveBeenCalled();
  });

  it("protects the pipeline listing before contacting either backend", async () => {
    const fetchMock = vi.fn();
    global.fetch = fetchMock;
    const request = (token?: string) =>
      new NextRequest("http://localhost:3000/api/gateway/team", {
        headers: token ? { Authorization: ["Bearer", token].join(" ") } : {},
      });

    expect((await teamGET(request())).status).toBe(503);
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";
    expect((await teamGET(request())).status).toBe(401);
    expect((await teamGET(request("wrong"))).status).toBe(401);
    expect(fetchMock).not.toHaveBeenCalled();
    expect(spawnMock).not.toHaveBeenCalled();
  });

  it("returns custom pipelines to an authenticated listing request", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";
    const pipelines = [{ name: "private-flow", steps: [{ prompt_template: "private prompt" }] }];
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ pipelines }),
    });

    const res = await teamGET(
      new NextRequest("http://localhost:3000/api/gateway/team", {
        headers: { Authorization: ["Bearer", "top-secret"].join(" ") },
      }),
    );
    expect(res.status).toBe(200);
    expect((await res.json()).pipelines).toEqual(pipelines);
  });

  it("returns custom pipelines from the local CLI after authentication", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";
    global.fetch = vi.fn().mockRejectedValue(new Error("offline"));
    const pipelines = [{ name: "private-flow", steps: [{ prompt_template: "private prompt" }] }];
    const child = makeMockChild();
    spawnMock.mockImplementation(() => {
      setTimeout(() => {
        child.stdout.emit("data", Buffer.from(JSON.stringify(pipelines)));
        child.emit("close", 0);
      }, 5);
      return child;
    });

    const res = await teamGET(
      new NextRequest("http://localhost:3000/api/gateway/team", {
        headers: { Authorization: ["Bearer", "top-secret"].join(" ") },
      }),
    );
    expect(res.status).toBe(200);
    expect((await res.json()).pipelines).toEqual(pipelines);
    expect(spawnMock).toHaveBeenCalledTimes(1);
  });

  it("rejects path traversal slugs and run IDs with 400", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";

    const badDel = new NextRequest("http://localhost:3000/api/gateway/team?name=../escape", {
      method: "DELETE",
      headers: { Authorization: "Bearer top-secret" },
    });
    expect((await teamDELETE(badDel)).status).toBe(400);

    const badRun = new NextRequest("http://localhost:3000/api/gateway/team/runs?id=../etc", {
      method: "GET",
      headers: { Authorization: "Bearer top-secret" },
    });
    expect((await runsGET(badRun)).status).toBe(400);

    const badStream = new NextRequest("http://localhost:3000/api/gateway/team/stream", {
      method: "POST",
      headers: { Authorization: "Bearer top-secret" },
      body: JSON.stringify({ pipeline: "../escape", task: "Audit" }),
    });
    expect((await streamPOST(badStream)).status).toBe(400);
  });

  it("streams simulated dry-run in Demo mode without requiring auth secret", async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error("gateway offline"));
    const req = new NextRequest("http://localhost:3000/api/gateway/team/stream", {
      method: "POST",
      body: JSON.stringify({
        pipeline: "parallel-deep-dive",
        task: "Inspect architecture",
        dry_run: true,
        demo: true,
      }),
    });
    const res = await streamPOST(req);
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toContain("text/event-stream");
    const text = await res.text();
    expect(text).toContain("event: pipeline_start");
    expect(text).toContain("event: step_complete");
    expect(text).toContain("event: pipeline_complete");
  });

  it("falls back to local Python CLI when Gateway is offline and handles error+close idempotently", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";
    global.fetch = vi.fn().mockRejectedValue(new Error("ECONNREFUSED"));

    const child = makeMockChild();
    spawnMock.mockImplementation(() => {
      setTimeout(() => {
        child.stdout.emit(
          "data",
          Buffer.from(
            JSON.stringify({ event: "pipeline_start", run_id: "teamrun-1122334455" }) + "\n",
          ),
        );
        child.emit("error", new Error("spawn uv ENOENT"));
        child.emit("close", 1, null);
      }, 5);
      return child;
    });

    const req = new NextRequest("http://localhost:3000/api/gateway/team/stream", {
      method: "POST",
      headers: { Authorization: "Bearer top-secret" },
      body: JSON.stringify({
        pipeline: "code-review",
        task: "Audit auth",
        dry_run: true,
      }),
    });
    const res = await streamPOST(req);
    expect(res.status).toBe(200);
    const text = await res.text();
    expect(text).toContain("event: pipeline_start");
    expect(text).toContain("event: pipeline_error");
    expect(spawnMock).toHaveBeenCalledTimes(1);
  });

  it("GET /api/gateway/team returns canonical 5 built-ins in demo fallback when offline", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";
    global.fetch = vi.fn().mockRejectedValue(new Error("offline"));
    const child = makeMockChild();
    spawnMock.mockImplementation(() => {
      setTimeout(() => {
        child.emit("error", new Error("no uv"));
        child.emit("close", 1, null);
      }, 5);
      return child;
    });

    const res = await teamGET(
      new NextRequest("http://localhost:3000/api/gateway/team", {
        headers: { Authorization: ["Bearer", "top-secret"].join(" ") },
      }),
    );
    expect(res.status).toBe(200);
    const data = await res.json();
    expect(data.ok).toBe(true);
    expect(data.pipelines.map((p: { name: string }) => p.name)).toEqual([
      "feature-delivery",
      "code-review",
      "research-brief",
      "daily-sync",
      "parallel-deep-dive",
    ]);
  });

  it("forwards client abort to upstream Gateway stream and clears connect timeout on headers", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";
    let capturedSignal: AbortSignal | undefined;

    const mockStream = new ReadableStream({
      start(controller) {
        controller.enqueue(new TextEncoder().encode("event: pipeline_start\ndata: {}\n\n"));
        controller.close();
      },
    });

    global.fetch = vi.fn().mockImplementation((_url: string, init?: RequestInit) => {
      capturedSignal = init?.signal ?? undefined;
      return Promise.resolve({ ok: true, body: mockStream });
    });

    const clientAbort = new AbortController();
    const req = new NextRequest("http://localhost:3000/api/gateway/team/stream", {
      method: "POST",
      headers: { Authorization: "Bearer top-secret" },
      body: JSON.stringify({ pipeline: "code-review", task: "Long live run", dry_run: false }),
      signal: clientAbort.signal,
    });

    const res = await streamPOST(req);
    expect(res.status).toBe(200);
    expect(capturedSignal).toBeDefined();
    expect(capturedSignal?.aborted).toBe(false);

    clientAbort.abort();
    expect(capturedSignal?.aborted).toBe(true);
  });

  it("passes '--' before positional pipeline and leading-dash task prompt in local CLI fallback", async () => {
    process.env.SAKTHAI_RUNNER_SECRET = "top-secret";
    global.fetch = vi.fn().mockRejectedValue(new Error("ECONNREFUSED"));

    const child = makeMockChild();
    spawnMock.mockImplementation(() => {
      setTimeout(() => {
        child.emit("close", 0, null);
      }, 5);
      return child;
    });

    const req = new NextRequest("http://localhost:3000/api/gateway/team/stream", {
      method: "POST",
      headers: { Authorization: "Bearer top-secret" },
      body: JSON.stringify({
        pipeline: "code-review",
        task: "- Bullet item 1\n- Bullet item 2",
        dry_run: true,
      }),
    });

    const res = await streamPOST(req);
    expect(res.status).toBe(200);
    await res.text();

    const spawnArgs = spawnMock.mock.calls[0]?.[1] as string[];
    const dashDashIdx = spawnArgs.indexOf("--");
    expect(dashDashIdx).toBeGreaterThan(-1);
    expect(spawnArgs[dashDashIdx + 1]).toBe("code-review");
    expect(spawnArgs[dashDashIdx + 2]).toBe("- Bullet item 1\n- Bullet item 2");
  });
});
