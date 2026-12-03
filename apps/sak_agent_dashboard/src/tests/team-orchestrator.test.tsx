import React from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  computeExecutionWaves,
  exportPipelineYaml,
  parsePipelineImport,
  resolveDependencies,
  validatePipelineDraft,
} from "@/components/pipelines/dag-utils";
import { CANONICAL_BUILTIN_PIPELINES } from "@/components/pipelines/types";
import { TeamPipelineVisualizer } from "@/components/TeamPipelineVisualizer";

describe("Pipeline DAG Utilities (dag-utils.ts)", () => {
  it("computes parallel waves for parallel-deep-dive accurately", () => {
    const defn = CANONICAL_BUILTIN_PIPELINES.find((p) => p.name === "parallel-deep-dive");
    expect(defn).toBeDefined();
    const waves = computeExecutionWaves(defn ? defn.steps : []);
    expect(waves.map((w) => w.map((s) => s.name))).toEqual([
      ["research", "architecture"],
      ["synthesis"],
      ["ops_audit"],
    ]);
  });

  it("preserves legacy stage dependencies when mixed with explicit depends_on", () => {
    const steps = [
      { index: 0, name: "step1", persona: "sakthai", prompt_template: "{task}", output_key: "o1" },
      { index: 1, name: "step2", persona: "sakking", prompt_template: "{o1}", output_key: "o2" },
      {
        index: 2,
        name: "step3",
        persona: "saksee",
        prompt_template: "{o1}",
        output_key: "o3",
        depends_on: ["step1"],
      },
    ];
    const deps = resolveDependencies(steps);
    expect(deps.step1).toEqual([]);
    expect(deps.step2).toEqual(["step1"]);
    expect(deps.step3).toEqual(["step1"]);
    const waves = computeExecutionWaves(steps);
    expect(waves.map((w) => w.map((s) => s.name))).toEqual([["step1"], ["step2", "step3"]]);
  });

  it("detects circular dependencies and forward placeholder warnings", () => {
    const cyclic = validatePipelineDraft({
      name: "bad-cycle",
      description: "Cycle",
      steps_count: 2,
      steps: [
        {
          index: 0,
          name: "a",
          persona: "sakthai",
          prompt_template: "{task}",
          output_key: "ka",
          depends_on: ["b"],
        },
        {
          index: 1,
          name: "b",
          persona: "sakking",
          prompt_template: "{task}",
          output_key: "kb",
          depends_on: ["a"],
        },
      ],
    });
    expect(cyclic.valid).toBe(false);
    expect(cyclic.errors.some((e) => e.includes("Circular dependency"))).toBe(true);

    const warnCheck = validatePipelineDraft({
      name: "forward-warn",
      description: "Forward var",
      steps_count: 2,
      steps: [
        {
          index: 0,
          name: "first",
          persona: "sakthai",
          prompt_template: "Need {future_key}",
          output_key: "first_out",
        },
        {
          index: 1,
          name: "second",
          persona: "sakking",
          prompt_template: "Got {first_out}",
          output_key: "future_key",
        },
      ],
    });
    expect(warnCheck.valid).toBe(true);
    expect(warnCheck.warnings.some((w) => w.includes("future_key"))).toBe(true);
  });

  it("round-trips JSON and YAML export/import cleanly", () => {
    const defn = CANONICAL_BUILTIN_PIPELINES[1];
    const yamlText = exportPipelineYaml(defn);
    expect(yamlText).toContain("name: code-review");
    const parsedYaml = parsePipelineImport(yamlText);
    expect(parsedYaml.name).toBe("code-review");
    expect(parsedYaml.steps.length).toBe(3);

    const parsedJson = parsePipelineImport(JSON.stringify(defn));
    expect(parsedJson.name).toBe("code-review");
  });
});

describe("Visual Multi-Agent Team Orchestrator UI", () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    window.sessionStorage.clear();
  });

  afterEach(() => {
    global.fetch = originalFetch;
    vi.restoreAllMocks();
  });

  it("reloads custom pipelines with the session token after unlocking", async () => {
    const custom = { ...CANONICAL_BUILTIN_PIPELINES[0], name: "private-flow", source: "custom" };
    const fetchMock = vi.fn().mockImplementation((_url: string, init?: RequestInit) => {
      const headers = init?.headers as Record<string, string>;
      return Promise.resolve({
        ok: headers?.Authorization === ["Bearer", "session-secret"].join(" "),
        json: async () => ({
          ok: true,
          mode: "local",
          pipelines: [...CANONICAL_BUILTIN_PIPELINES, custom],
        }),
      });
    });
    global.fetch = fetchMock;
    render(<TeamPipelineVisualizer />);

    fireEvent.change(screen.getByLabelText(/Orchestrator/), {
      target: { value: "session-secret" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save Token/i }));

    await waitFor(() => {
      expect(fetchMock.mock.calls.some(([url, init]) => {
        const headers = (init as RequestInit | undefined)?.headers as Record<string, string>;
        return url === "/api/gateway/team" &&
          headers?.Authorization === ["Bearer", "session-secret"].join(" ");
      })).toBe(true);
    });
    expect(await screen.findByText("private-flow")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Lock/i }));
    expect(screen.queryByText("private-flow")).not.toBeInTheDocument();
  });

  it("defaults Dry-Run ON, sends sessionStorage Bearer token, and clones/saves custom pipelines", async () => {
    const fetchMock = vi.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (url.includes("/api/gateway/team/runs")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ok: true,
              count: 1,
              runs: [
                {
                  run_id: "teamrun-aabbccddee",
                  pipeline_name: "code-review",
                  task: "Audit auth",
                  dry_run: true,
                  status: "failed",
                  started_at: "2026-12-02T10:00:00Z",
                  updated_at: "2026-12-02T10:01:00Z",
                  total_duration_ms: 88,
                  total_tokens: 45,
                  steps_total: 3,
                  steps_completed: 1,
                  steps_failed: 1,
                },
              ],
            }),
        });
      }
      if (url.includes("/api/gateway/team") && init?.method === "POST") {
        const parsedBody = JSON.parse(String(init.body || "{}"));
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ok: true,
              status: "saved",
              pipeline: { ...parsedBody.pipeline, source: "custom" },
            }),
        });
      }
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            ok: true,
            mode: "local",
            count: CANONICAL_BUILTIN_PIPELINES.length,
            pipelines: CANONICAL_BUILTIN_PIPELINES,
          }),
      });
    });
    global.fetch = fetchMock;

    await act(async () => {
      render(<TeamPipelineVisualizer />);
    });

    // Dry-run defaults ON -> CTA reads "Run Dry-Run Preflight"
    expect(screen.getByText(/Run Dry-Run Preflight/i)).toBeInTheDocument();

    // Toggling Dry-Run OFF switches CTA to "Execute Live Pipeline"
    const dryRunToggle = screen.getByLabelText(/Dry-Run \(\$0\.00 Preflight\)/i);
    fireEvent.click(dryRunToggle);
    expect(screen.getByText(/Execute Live Pipeline/i)).toBeInTheDocument();

    // Unlock Bearer token stored in sessionStorage
    const tokenInput = screen.getByPlaceholderText(/Paste orchestrator Bearer token/i);
    fireEvent.change(tokenInput, { target: { value: "my-session-secret" } });
    fireEvent.click(screen.getByRole("button", { name: /Save Token/i }));
    expect(window.sessionStorage.getItem("sakthai_orchestrator_token")).toBe("my-session-secret");

    // Clone & Customize opens Builder modal and saves with Authorization header
    fireEvent.click(screen.getByRole("button", { name: /Clone & Customize/i }));
    const nameInput = screen.getByLabelText(/Pipeline Slug/i) as HTMLInputElement;
    expect(nameInput.value).toMatch(/-custom$/);
    fireEvent.click(screen.getByRole("button", { name: /Save Pipeline/i }));

    await waitFor(() => {
      const saveCall = fetchMock.mock.calls.find(
        ([u, init]) =>
          String(u) === "/api/gateway/team" && (init as RequestInit | undefined)?.method === "POST",
      );
      expect(saveCall).toBeDefined();
      const headers = ((saveCall?.[1] as RequestInit)?.headers ?? {}) as Record<string, string>;
      expect(headers.Authorization).toBe("Bearer my-session-secret");
    });
  });

  it("loads Run History, displays a historical run on the canvas, and dispatches Retry from Step", async () => {
    window.sessionStorage.setItem("sakthai_orchestrator_token", "resume-token");

    const mockStream = new ReadableStream({
      start(controller) {
        controller.enqueue(
          new TextEncoder().encode(
            `event: pipeline_start\ndata: ${JSON.stringify({ run_id: "teamrun-9988776655", total_steps: 3 })}\n\n` +
              `event: pipeline_complete\ndata: ${JSON.stringify({ ok: true, run_id: "teamrun-9988776655", total_duration_ms: 15, final_output: "Resumed ok" })}\n\n` +
              "event: done\ndata: [DONE]\n\n",
          ),
        );
        controller.close();
      },
    });

    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes("/api/gateway/team/runs?id=teamrun-aabbccddee")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ok: true,
              run: {
                run_id: "teamrun-aabbccddee",
                pipeline_name: "code-review",
                task: "Audit auth",
                dry_run: true,
                status: "failed",
                started_at: "2026-12-02T10:00:00Z",
                updated_at: "2026-12-02T10:01:00Z",
                total_duration_ms: 88,
                total_tokens: 45,
                context: { task: "Audit auth", scope: "scoped ok" },
                steps: [
                  {
                    index: 0,
                    name: "scope",
                    persona: "sakthai",
                    output_key: "scope",
                    status: "completed",
                    output: "scoped ok",
                    duration_ms: 30,
                  },
                  {
                    index: 1,
                    name: "review",
                    persona: "saksee",
                    output_key: "review",
                    status: "failed",
                    error: "timeout",
                    duration_ms: 58,
                  },
                  {
                    index: 2,
                    name: "verification",
                    persona: "sakjules",
                    output_key: "verification",
                    status: "skipped",
                    output: "",
                  },
                ],
              },
            }),
        });
      }
      if (url.includes("/api/gateway/team/runs")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              ok: true,
              count: 1,
              runs: [
                {
                  run_id: "teamrun-aabbccddee",
                  pipeline_name: "code-review",
                  task: "Audit auth",
                  dry_run: true,
                  status: "failed",
                  started_at: "2026-12-02T10:00:00Z",
                  updated_at: "2026-12-02T10:01:00Z",
                  total_duration_ms: 88,
                  total_tokens: 45,
                  steps_total: 3,
                  steps_completed: 1,
                  steps_failed: 1,
                },
              ],
            }),
        });
      }
      if (url.includes("/api/gateway/team/stream")) {
        return Promise.resolve({ ok: true, body: mockStream });
      }
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            ok: true,
            mode: "local",
            count: CANONICAL_BUILTIN_PIPELINES.length,
            pipelines: CANONICAL_BUILTIN_PIPELINES,
          }),
      });
    });
    global.fetch = fetchMock;

    await act(async () => {
      render(<TeamPipelineVisualizer />);
    });

    fireEvent.click(screen.getByRole("button", { name: /Run History/i }));
    const runRow = await screen.findByText("teamrun-aabbccddee");
    fireEvent.click(runRow);

    const retryButtons = await screen.findAllByRole("button", { name: /Retry from here/i });
    expect(retryButtons.length).toBeGreaterThan(0);
    fireEvent.click(retryButtons[1]);

    await waitFor(() => {
      const streamCall = fetchMock.mock.calls.find(([u]) =>
        String(u).includes("/api/gateway/team/stream"),
      );
      expect(streamCall).toBeDefined();
      const body = JSON.parse(String((streamCall?.[1] as RequestInit)?.body || "{}"));
      expect(body.resume_run_id).toBe("teamrun-aabbccddee");
      expect(body.from_step).toBe("review");
    });
  });

  it("maps step_skipped(cached_from_checkpoint) to Cached badge, clears stale output on retry, and supports Parallel Group in Builder", async () => {
    const mockStream = new ReadableStream({
      start(controller) {
        controller.enqueue(
          new TextEncoder().encode(
            `event: pipeline_start\ndata: ${JSON.stringify({ run_id: "teamrun-demo123456", total_steps: 3 })}\n\n` +
              `event: step_skipped\ndata: ${JSON.stringify({ step_index: 0, step_name: "scope", persona: "sakthai", reason: "cached_from_checkpoint", output: "cached scope result" })}\n\n` +
              `event: step_start\ndata: ${JSON.stringify({ step_index: 1, step_name: "review", persona: "saksee" })}\n\n` +
              `event: step_complete\ndata: ${JSON.stringify({ step_index: 1, step_name: "review", persona: "saksee", output: "fresh review", duration_ms: 12 })}\n\n` +
              `event: pipeline_complete\ndata: ${JSON.stringify({ ok: true, run_id: "teamrun-demo123456", total_duration_ms: 12, final_output: "fresh review" })}\n\n` +
              "event: done\ndata: [DONE]\n\n",
          ),
        );
        controller.close();
      },
    });

    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes("/api/gateway/team/stream")) {
        return Promise.resolve({ ok: true, body: mockStream });
      }
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            ok: true,
            mode: "demo",
            count: CANONICAL_BUILTIN_PIPELINES.length,
            pipelines: CANONICAL_BUILTIN_PIPELINES,
          }),
      });
    });
    global.fetch = fetchMock;

    await act(async () => {
      render(<TeamPipelineVisualizer />);
    });

    // Run Demo dry-run preflight -> step_skipped(cached_from_checkpoint) must render "Cached"
    fireEvent.click(screen.getByRole("button", { name: /Run Dry-Run Preflight/i }));
    await waitFor(() => {
      expect(screen.getByText("Cached")).toBeInTheDocument();
    });

    // Clicking "Retry from here" in Demo mode must keep demo: true
    const retryButtons = await screen.findAllByRole("button", { name: /Retry from here/i });
    fireEvent.click(retryButtons[1]);
    await waitFor(() => {
      const streamCalls = fetchMock.mock.calls.filter(([u]) =>
        String(u).includes("/api/gateway/team/stream"),
      );
      expect(streamCalls.length).toBeGreaterThanOrEqual(2);
      const retryBody = JSON.parse(String((streamCalls[1]?.[1] as RequestInit)?.body || "{}"));
      expect(retryBody.demo).toBe(true);
      expect(retryBody.from_step).toBe("review");
    });

    // Builder Modal exposes Parallel Group field for Wave-1 parallel steps
    fireEvent.click(screen.getByRole("button", { name: /New Pipeline/i }));
    expect(screen.getByPlaceholderText(/e\.g\. discovery/i)).toBeInTheDocument();
  });
});
