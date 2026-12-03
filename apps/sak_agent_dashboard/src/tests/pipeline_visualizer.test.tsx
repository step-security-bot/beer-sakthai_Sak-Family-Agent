import React from "react";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { GET as streamGET, POST as streamPOST } from "@/app/api/gateway/team/stream/route";
import { TeamPipelineVisualizer } from "@/components/TeamPipelineVisualizer";
import { CANONICAL_BUILTIN_PIPELINES } from "@/components/pipelines/types";
import { NextRequest } from "next/server";

describe("TeamPipelineVisualizer & Streaming Route", () => {
  const originalFetch = global.fetch;
  const savedEnv = { ...process.env };

  beforeEach(() => {
    process.env.SAKTHAI_RUNNER_SECRET = "test-orchestrator-secret";
  });

  afterEach(() => {
    global.fetch = originalFetch;
    process.env = { ...savedEnv };
    vi.restoreAllMocks();
  });

  describe("Stream API Route (/api/gateway/team/stream)", () => {
    it("GET proxies SSE event stream from upstream gateway when authorized", async () => {
      const mockStream = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode("event: pipeline_start\ndata: {}\n\n"));
          controller.close();
        },
      });

      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        body: mockStream,
      });

      const req = new NextRequest(
        "http://localhost:3000/api/gateway/team/stream?pipeline=code-review&task=Test",
        { headers: { Authorization: "Bearer test-orchestrator-secret" } },
      );
      const res = await streamGET(req);
      expect(res.status).toBe(200);
      expect(res.headers.get("content-type")).toContain("text/event-stream");
    });

    it("POST proxies JSON body to upstream gateway stream when authorized", async () => {
      const mockStream = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode("event: step_token\ndata: {}\n\n"));
          controller.close();
        },
      });

      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        body: mockStream,
      });

      const req = new NextRequest("http://localhost:3000/api/gateway/team/stream", {
        method: "POST",
        headers: { Authorization: "Bearer test-orchestrator-secret" },
        body: JSON.stringify({ pipeline: "code-review", task: "Review PR" }),
      });
      const res = await streamPOST(req);
      expect(res.status).toBe(200);
      expect(res.headers.get("content-type")).toContain("text/event-stream");
    });
  });

  describe("TeamPipelineVisualizer Component", () => {
    beforeEach(() => {
      global.fetch = vi.fn().mockResolvedValue({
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

    it("renders canonical 5 pipeline buttons and initial code-review DAG stage nodes", async () => {
      await act(async () => {
        render(<TeamPipelineVisualizer />);
      });

      expect(screen.getByText("Live Multi-Agent Pipeline & DAG Visualizer")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /feature-delivery/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /code-review/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /research-brief/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /daily-sync/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /parallel-deep-dive/i })).toBeInTheDocument();

      // Check canonical code-review stage cards
      expect(screen.getByText("scope")).toBeInTheDocument();
      expect(screen.getByText("review")).toBeInTheDocument();
      expect(screen.getByText("verification")).toBeInTheDocument();
    });

    it("switches pipeline when clicking a pipeline selector button", async () => {
      await act(async () => {
        render(<TeamPipelineVisualizer />);
      });

      const researchBtn = screen.getByRole("button", { name: /research-brief/i });
      fireEvent.click(researchBtn);

      expect(screen.getByText("framing")).toBeInTheDocument();
      expect(screen.getByText("investigation")).toBeInTheDocument();
      expect(screen.getByText("synthesis")).toBeInTheDocument();
    });

    it("allows editing task prompt and shows Dry-Run default CTA", async () => {
      await act(async () => {
        render(<TeamPipelineVisualizer />);
      });

      const textarea = screen.getByLabelText(/Execution Task Prompt:/i) as HTMLTextAreaElement;
      fireEvent.change(textarea, { target: { value: "New custom analysis prompt" } });
      expect(textarea.value).toBe("New custom analysis prompt");

      const execBtn = screen.getByRole("button", { name: /Run Dry-Run Preflight/i });
      expect(execBtn).toBeInTheDocument();
      expect(execBtn).not.toBeDisabled();
    });
  });
});
