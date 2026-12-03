"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import {
  Check,
  CheckCircle2,
  Copy,
  CopyPlus,
  Edit3,
  History,
  KeyRound,
  Layers,
  Loader2,
  Lock,
  Play,
  Plus,
  RotateCcw,
  ShieldCheck,
  Terminal,
  Trash2,
  Workflow,
} from "lucide-react";

import { PipelineBuilderModal } from "./pipelines/PipelineBuilderModal";
import { PipelineDagCanvas } from "./pipelines/PipelineDagCanvas";
import { RunHistoryPanel } from "./pipelines/RunHistoryPanel";
import {
  CANONICAL_BUILTIN_PIPELINES,
  type PipelineDefinitionMeta,
  type StepExecutionState,
  type StepStatus,
  type TeamRunDetail,
  type TeamRunSummary,
} from "./pipelines/types";

const TOKEN_STORAGE_KEY = "sakthai_orchestrator_token";
const tokenListeners = new Set<() => void>();

function subscribeSessionToken(callback: () => void): () => void {
  tokenListeners.add(callback);
  return () => {
    tokenListeners.delete(callback);
  };
}

function readSessionToken(): string {
  if (typeof window === "undefined") return "";
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY) ?? "";
  } catch {
    return "";
  }
}

function writeSessionToken(value: string): void {
  if (typeof window === "undefined") return;
  try {
    if (value) {
      window.sessionStorage.setItem(TOKEN_STORAGE_KEY, value);
    } else {
      window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // storage unavailable
  }
  tokenListeners.forEach((listener) => listener());
}

function getInitialStepStates(
  pipeline: PipelineDefinitionMeta,
): Record<string, StepExecutionState> {
  const initialStates: Record<string, StepExecutionState> = {};
  pipeline.steps.forEach((step, idx) => {
    initialStates[step.name] = {
      index: step.index ?? idx,
      name: step.name,
      persona: step.persona,
      output_key: step.output_key,
      parallel_group: step.parallel_group,
      depends_on: step.depends_on,
      status: "idle",
      output: "",
      tokens: [],
    };
  });
  return initialStates;
}

function normalizeStepStatus(raw: string | undefined): StepStatus {
  if (
    raw === "idle" ||
    raw === "cached" ||
    raw === "running" ||
    raw === "completed" ||
    raw === "failed" ||
    raw === "skipped"
  ) {
    return raw;
  }
  return "idle";
}

function defaultPipelineFor(pipelines: PipelineDefinitionMeta[]): PipelineDefinitionMeta {
  return (
    pipelines.find((p) => p.name === "code-review") ??
    pipelines[0] ??
    CANONICAL_BUILTIN_PIPELINES[0]
  );
}

export function TeamPipelineVisualizer() {
  const [pipelines, setPipelines] = useState<PipelineDefinitionMeta[]>(CANONICAL_BUILTIN_PIPELINES);
  const [backendMode, setBackendMode] = useState<"gateway" | "local" | "demo">("demo");
  const [selectedPipelineName, setSelectedPipelineName] = useState<string>("code-review");
  const [snapshotPipeline, setSnapshotPipeline] = useState<PipelineDefinitionMeta | null>(null);
  const [taskPrompt, setTaskPrompt] = useState<string>(
    "Audit Gateway SSE streaming and implement live team pipeline DAG visualizer",
  );
  const [dryRun, setDryRun] = useState<boolean>(true);
  const [isExecuting, setIsExecuting] = useState<boolean>(false);
  const [stepStates, setStepStates] = useState<Record<string, StepExecutionState>>(() =>
    getInitialStepStates(defaultPipelineFor(CANONICAL_BUILTIN_PIPELINES)),
  );
  const [finalOutput, setFinalOutput] = useState<string>("");
  const [totalDurationMs, setTotalDurationMs] = useState<number | null>(null);
  const [runId, setRunId] = useState<string | null>(null);
  const [logs, setLogs] = useState<string[]>([]);
  const [copied, setCopied] = useState<boolean>(false);

  // Session-only Bearer token unlock (never persisted to localStorage)
  const sessionToken = useSyncExternalStore(subscribeSessionToken, readSessionToken, () => "");
  const [tokenDraft, setTokenDraft] = useState<string>("");

  // Builder Modal state
  const [builderState, setBuilderState] = useState<{
    open: boolean;
    mode: "new" | "edit" | "clone";
  }>({ open: false, mode: "new" });

  // Run History state
  const [historyOpen, setHistoryOpen] = useState<boolean>(false);
  const [runs, setRuns] = useState<TeamRunSummary[]>([]);
  const [runsLoading, setRunsLoading] = useState<boolean>(false);
  const [runsError, setRunsError] = useState<string | null>(null);

  const terminalRef = useRef<HTMLDivElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const currentPipeline = useMemo(
    () =>
      snapshotPipeline ??
      pipelines.find((p) => p.name === selectedPipelineName) ??
      defaultPipelineFor(pipelines),
    [pipelines, selectedPipelineName, snapshotPipeline],
  );

  const buildAuthHeaders = useCallback(
    (extra?: Record<string, string>): Record<string, string> => {
      const headers: Record<string, string> = { ...(extra ?? {}) };
      if (sessionToken) {
        headers.Authorization = `Bearer ${sessionToken}`;
      }
      return headers;
    },
    [sessionToken],
  );

  const fetchPipelines = useCallback(async (signal: AbortSignal) => {
    try {
      const res = await fetch("/api/gateway/team", {
        method: "GET",
        headers: buildAuthHeaders(),
        cache: "no-store",
        signal,
      });
      if (signal.aborted) return;
      if (!res.ok) {
        setPipelines(CANONICAL_BUILTIN_PIPELINES);
        setBackendMode("demo");
        return;
      }
      const data = (await res.json()) as {
        ok?: boolean;
        mode?: "gateway" | "local" | "demo";
        pipelines?: PipelineDefinitionMeta[];
      };
      if (signal.aborted) return;
      if (data.mode) setBackendMode(data.mode);
      if (Array.isArray(data.pipelines) && data.pipelines.length > 0) {
        setPipelines(data.pipelines);
      }
    } catch {
      // Keep canonical built-ins if fetch fails
    }
  }, [buildAuthHeaders]);

  useEffect(() => {
    const controller = new AbortController();
    void fetchPipelines(controller.signal);
    return () => controller.abort();
  }, [fetchPipelines]);

  // Auto-scroll terminal when new logs or tokens arrive
  useEffect(() => {
    if (terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
    }
  }, [logs, stepStates]);

  const fetchRuns = useCallback(async () => {
    setRunsLoading(true);
    setRunsError(null);
    try {
      const res = await fetch("/api/gateway/team/runs?limit=25", {
        method: "GET",
        headers: buildAuthHeaders({ Accept: "application/json" }),
        cache: "no-store",
      });
      const data = (await res.json()) as {
        ok?: boolean;
        runs?: TeamRunSummary[];
        error?: string;
      };
      if (!res.ok || !data.ok) {
        setRunsError(
          data.error ||
            `Unable to load runs (HTTP ${res.status}). Unlock Bearer token if running locally.`,
        );
        return;
      }
      setRuns(Array.isArray(data.runs) ? data.runs : []);
    } catch (err: unknown) {
      setRunsError(err instanceof Error ? err.message : String(err));
    } finally {
      setRunsLoading(false);
    }
  }, [buildAuthHeaders]);

  const handleToggleHistory = () => {
    const nextOpen = !historyOpen;
    setHistoryOpen(nextOpen);
    if (nextOpen) {
      void fetchRuns();
    }
  };

  const handleSelectRun = async (targetRunId: string) => {
    if (isExecuting) return;
    setRunsError(null);
    try {
      const res = await fetch(
        `/api/gateway/team/runs?id=${encodeURIComponent(targetRunId)}`,
        {
          method: "GET",
          headers: buildAuthHeaders({ Accept: "application/json" }),
          cache: "no-store",
        },
      );
      const data = (await res.json()) as {
        ok?: boolean;
        run?: TeamRunDetail;
        error?: string;
      };
      if (!res.ok || !data.ok || !data.run) {
        setRunsError(data.error || `Failed to load run ${targetRunId}`);
        return;
      }

      const detail = data.run;
      const inList = pipelines.find((p) => p.name === detail.pipeline_name);
      const matchedPipeline = inList ?? detail.pipeline_snapshot ?? currentPipeline;

      setSnapshotPipeline(inList ? null : detail.pipeline_snapshot ?? null);
      setSelectedPipelineName(matchedPipeline.name);
      setTaskPrompt(detail.task || taskPrompt);
      setRunId(detail.run_id);
      setTotalDurationMs(detail.total_duration_ms ?? null);

      const hydrated = getInitialStepStates(matchedPipeline);
      let lastCompletedOutput = "";
      for (const s of detail.steps ?? []) {
        const key = s.name || s.step || "";
        if (!key) continue;
        const base = hydrated[key] ?? {
          index: s.index ?? 0,
          name: key,
          persona: s.persona,
          output_key: s.output_key,
          status: "idle" as StepStatus,
          output: "",
          tokens: [],
        };
        const status = normalizeStepStatus(s.status);
        hydrated[key] = {
          ...base,
          status,
          output: s.output ?? "",
          error: s.error,
          duration_ms: s.duration_ms,
          tokenCount: s.tokens,
        };
        if (s.output) {
          lastCompletedOutput = s.output;
        }
      }
      setStepStates(hydrated);
      setFinalOutput(lastCompletedOutput);
      setLogs([
        `[Checkpoint Loaded] Run ${detail.run_id} (${detail.pipeline_name}) · Status: ${detail.status}`,
      ]);
    } catch (err: unknown) {
      setRunsError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleSelectPipeline = (pipelineName: string) => {
    if (isExecuting) return;
    setSnapshotPipeline(null);
    setSelectedPipelineName(pipelineName);
    const pipe = pipelines.find((p) => p.name === pipelineName) ?? defaultPipelineFor(pipelines);
    setStepStates(getInitialStepStates(pipe));
    setFinalOutput("");
    setTotalDurationMs(null);
    setRunId(null);
    setLogs([]);
  };

  const runStream = async (options?: { resumeRunId?: string; fromStep?: string }) => {
    if (isExecuting) return;
    if (!options?.resumeRunId && !taskPrompt.trim()) return;

    setIsExecuting(true);
    setFinalOutput("");
    setTotalDurationMs(null);
    const modeLabel = dryRun ? "DRY-RUN ($0.00)" : "LIVE";
    setLogs([
      options?.resumeRunId
        ? `[System] Resuming ${options.resumeRunId} from step '${options.fromStep ?? "start"}' (${modeLabel})...`
        : `[System] Initializing '${currentPipeline.name}' (${modeLabel})...`,
    ]);

    if (!options?.resumeRunId) {
      setStepStates(getInitialStepStates(currentPipeline));
    }

    const controller = new AbortController();
    abortControllerRef.current = controller;

    const useDemo = backendMode === "demo" && !sessionToken && dryRun;

    try {
      const response = await fetch("/api/gateway/team/stream", {
        method: "POST",
        headers: buildAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          pipeline: currentPipeline.name,
          task: taskPrompt.trim(),
          dry_run: dryRun,
          resume_run_id: options?.resumeRunId ?? null,
          from_step: options?.fromStep ?? null,
          demo: useDemo,
        }),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        let errDetail = `HTTP ${response.status}`;
        try {
          const errJson = (await response.json()) as { error?: string };
          if (errJson.error) errDetail = errJson.error;
        } catch {
          // non-JSON response
        }
        throw new Error(`Pipeline stream request failed (${errDetail})`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      const resolveStepName = (parsed: Record<string, unknown>): string => {
        if (typeof parsed.step_name === "string" && parsed.step_name) {
          return parsed.step_name;
        }
        if (typeof parsed.step_index === "number") {
          const matched = currentPipeline.steps[parsed.step_index];
          if (matched) return matched.name;
        }
        return "";
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() ?? "";

        for (const block of blocks) {
          const trimmed = block.trim();
          if (!trimmed) continue;

          let eventName = "message";
          let eventData = "";

          for (const line of trimmed.split("\n")) {
            if (line.startsWith("event: ")) {
              eventName = line.slice(7).trim();
            } else if (line.startsWith("data: ")) {
              eventData = line.slice(6).trim();
            }
          }

          if (eventData === "[DONE]" || eventName === "done") {
            setLogs((prev) => [...prev, "[System] Team pipeline stream closed."]);
            continue;
          }

          try {
            const parsed = JSON.parse(eventData) as Record<string, unknown>;
            const stepName = resolveStepName(parsed);

            if (eventName === "pipeline_start") {
              if (typeof parsed.run_id === "string") setRunId(parsed.run_id);
              setLogs((prev) => [
                ...prev,
                `[Pipeline Started] Run ID: ${String(parsed.run_id ?? "")} | Steps: ${String(parsed.total_steps ?? currentPipeline.steps.length)}`,
              ]);
            } else if (eventName === "step_cached" && stepName) {
              setStepStates((prev) => ({
                ...prev,
                [stepName]: {
                  ...(prev[stepName] ?? {
                    index: 0,
                    name: stepName,
                    persona: String(parsed.persona ?? "sakthai"),
                    tokens: [],
                    output: "",
                  }),
                  status: "cached",
                  output: typeof parsed.output === "string" ? parsed.output : "",
                },
              }));
              setLogs((prev) => [...prev, `[Step Cached] ${stepName} reused from checkpoint`]);
            } else if (eventName === "step_start" && stepName) {
              setStepStates((prev) => ({
                ...prev,
                [stepName]: {
                  ...(prev[stepName] ?? {
                    index: 0,
                    name: stepName,
                    persona: String(parsed.persona ?? "sakthai"),
                  }),
                  status: "running",
                  output: "",
                  tokens: [],
                  duration_ms: undefined,
                  tokenCount: undefined,
                  error: undefined,
                  skipReason: undefined,
                },
              }));
              setLogs((prev) => [
                ...prev,
                `[Step Running] ${stepName} (${String(parsed.persona ?? "")}) started...`,
              ]);
            } else if (eventName === "step_token" && stepName) {
              const tok = typeof parsed.token === "string" ? parsed.token : "";
              setStepStates((prev) => {
                const existing = prev[stepName];
                if (!existing) return prev;
                return {
                  ...prev,
                  [stepName]: { ...existing, tokens: [...existing.tokens, tok] },
                };
              });
            } else if (eventName === "step_complete" && stepName) {
              setStepStates((prev) => ({
                ...prev,
                [stepName]: {
                  ...(prev[stepName] ?? {
                    index: 0,
                    name: stepName,
                    persona: String(parsed.persona ?? "sakthai"),
                    tokens: [],
                  }),
                  status: "completed",
                  output: typeof parsed.output === "string" ? parsed.output : "",
                  duration_ms:
                    typeof parsed.duration_ms === "number" ? parsed.duration_ms : undefined,
                  tokenCount: typeof parsed.tokens === "number" ? parsed.tokens : undefined,
                },
              }));
              setLogs((prev) => [
                ...prev,
                `[Step Completed] ${stepName} (${String(parsed.duration_ms ?? 0)}ms)`,
              ]);
            } else if (eventName === "step_failed" && stepName) {
              const errMsg = typeof parsed.error === "string" ? parsed.error : "Step failed";
              setStepStates((prev) => ({
                ...prev,
                [stepName]: {
                  ...(prev[stepName] ?? {
                    index: 0,
                    name: stepName,
                    persona: String(parsed.persona ?? "sakthai"),
                    tokens: [],
                    output: "",
                  }),
                  status: "failed",
                  error: errMsg,
                  duration_ms:
                    typeof parsed.duration_ms === "number" ? parsed.duration_ms : undefined,
                },
              }));
              setLogs((prev) => [...prev, `[Step FAILED] ${stepName}: ${errMsg}`]);
            } else if (eventName === "step_skipped" && stepName) {
              const reason =
                typeof parsed.reason === "string" ? parsed.reason : "upstream_failed";
              const isCachedSkip = reason === "cached_from_checkpoint";
              setStepStates((prev) => {
                const existing = prev[stepName] ?? {
                  index: 0,
                  name: stepName,
                  persona: String(parsed.persona ?? "sakthai"),
                  tokens: [],
                  output: "",
                };
                return {
                  ...prev,
                  [stepName]: {
                    ...existing,
                    status: isCachedSkip ? "cached" : "skipped",
                    output:
                      isCachedSkip && typeof parsed.output === "string"
                        ? parsed.output
                        : existing.output,
                    skipReason: reason,
                  },
                };
              });
              setLogs((prev) => [
                ...prev,
                isCachedSkip
                  ? `[Step Cached] ${stepName} reused from checkpoint`
                  : `[Step Skipped] ${stepName} (${reason})`,
              ]);
            } else if (eventName === "pipeline_complete") {
              setFinalOutput(typeof parsed.final_output === "string" ? parsed.final_output : "");
              setTotalDurationMs(
                typeof parsed.total_duration_ms === "number" ? parsed.total_duration_ms : 0,
              );
              setLogs((prev) => [
                ...prev,
                `[Pipeline Complete] Status: ${String(parsed.status ?? "completed")} | Duration: ${String(parsed.total_duration_ms ?? 0)}ms`,
              ]);
            } else if (eventName === "pipeline_error") {
              setLogs((prev) => [
                ...prev,
                `[Pipeline Error] ${String(parsed.error ?? "Unknown error")}`,
              ]);
            }
          } catch {
            // Ignore partial/malformed SSE frames
          }
        }
      }
    } catch (err: unknown) {
      if ((err as Error).name !== "AbortError") {
        const errorMsg = err instanceof Error ? err.message : String(err);
        setLogs((prev) => [...prev, `[Execution Error] ${errorMsg}`]);
      }
    } finally {
      setIsExecuting(false);
      abortControllerRef.current = null;
    }
  };

  const handleStopPipeline = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
      setIsExecuting(false);
      setLogs((prev) => [...prev, "[System] Pipeline execution aborted by user."]);
    }
  };

  const handleRetryFromStep = (stepName: string) => {
    if (!runId || isExecuting) return;
    void runStream({ resumeRunId: runId, fromStep: stepName });
  };

  const handleSavePipeline = async (
    pipeline: PipelineDefinitionMeta,
  ): Promise<{ ok: boolean; error?: string }> => {
    const res = await fetch("/api/gateway/team", {
      method: "POST",
      headers: buildAuthHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ action: "save", pipeline }),
    });
    const data = (await res.json()) as {
      ok?: boolean;
      error?: string;
      pipeline?: PipelineDefinitionMeta;
    };
    if (!res.ok || !data.ok) {
      return { ok: false, error: data.error || `Save failed (HTTP ${res.status})` };
    }

    const saved = data.pipeline ?? { ...pipeline, source: "custom" as const };
    setPipelines((prev) => {
      const exists = prev.some((p) => p.name === saved.name);
      return exists ? prev.map((p) => (p.name === saved.name ? saved : p)) : [...prev, saved];
    });
    setSelectedPipelineName(saved.name);
    setStepStates(getInitialStepStates(saved));
    setLogs((prev) => [...prev, `[Registry] Saved custom pipeline '${saved.name}'.`]);
    return { ok: true };
  };

  const handleDeletePipeline = async () => {
    if (currentPipeline.source !== "custom" || isExecuting) return;
    try {
      const res = await fetch(
        `/api/gateway/team?name=${encodeURIComponent(currentPipeline.name)}`,
        {
          method: "DELETE",
          headers: buildAuthHeaders(),
        },
      );
      const data = (await res.json()) as { ok?: boolean; error?: string };
      if (!res.ok || !data.ok) {
        setLogs((prev) => [
          ...prev,
          `[Registry Error] ${data.error || `Delete failed (HTTP ${res.status})`}`,
        ]);
        return;
      }
      const deletedName = currentPipeline.name;
      setPipelines((prev) => {
        const remaining = prev.filter((p) => p.name !== deletedName);
        const fallback = defaultPipelineFor(remaining);
        setSelectedPipelineName(fallback.name);
        setStepStates(getInitialStepStates(fallback));
        return remaining;
      });
      setLogs((prev) => [...prev, `[Registry] Deleted custom pipeline '${deletedName}'.`]);
    } catch (err: unknown) {
      setLogs((prev) => [
        ...prev,
        `[Registry Error] ${err instanceof Error ? err.message : String(err)}`,
      ]);
    }
  };

  const handleSaveToken = () => {
    const trimmed = tokenDraft.trim();
    if (!trimmed) return;
    writeSessionToken(trimmed);
    setTokenDraft("");
  };

  const handleClearToken = () => {
    writeSessionToken("");
    setTokenDraft("");
    setPipelines(CANONICAL_BUILTIN_PIPELINES);
    setBackendMode("demo");
  };

  const handleCopyOutput = () => {
    if (!finalOutput) return;
    navigator.clipboard.writeText(finalOutput);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const modeBadgeLabel =
    backendMode === "gateway"
      ? "Gateway Connected"
      : backendMode === "local"
        ? "Local CLI Fallback"
        : "Demo Dry-Run Mode";

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold font-display text-fg tracking-tight flex items-center gap-2">
            <Workflow className="h-5 w-5 text-hue-cyan" aria-hidden="true" />
            Live Multi-Agent Pipeline &amp; DAG Visualizer
          </h3>
          <p className="text-xs text-fg-3 mt-0.5">
            DAG wave orchestration, custom workflow builder, checkpoint resume, and live SSE stage telemetry
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
          <span className="px-3 py-1 rounded-full bg-panel border border-line text-fg-2">
            {modeBadgeLabel}
          </span>
          {runId && (
            <span className="px-3 py-1 rounded-full bg-panel border border-line text-hue-cyan">
              Run: {runId}
            </span>
          )}
          {totalDurationMs !== null && (
            <span className="px-3 py-1 rounded-full bg-panel border border-line text-hue-emerald">
              {totalDurationMs} ms
            </span>
          )}
        </div>
      </div>

      {/* Pipeline Selector & Action Toolbar */}
      <div className="flex flex-col gap-3 border-b border-line pb-4">
        <div className="flex flex-wrap items-center gap-2">
          {pipelines.map((p) => {
            const isSelected = p.name === currentPipeline.name;
            return (
              <button
                key={p.name}
                type="button"
                disabled={isExecuting}
                onClick={() => handleSelectPipeline(p.name)}
                className={`px-3.5 py-2 rounded-xl text-xs font-mono border transition-all flex items-center gap-2 ${
                  isSelected
                    ? "bg-hue-cyan-tint/60 text-hue-cyan border-hue-cyan-line/60 shadow-xs"
                    : "bg-panel/50 text-fg-3 border-line hover:border-line-strong hover:text-fg"
                } ${isExecuting ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}`}
              >
                <Layers className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="font-semibold">{p.name}</span>
                <span className="text-[10px] opacity-75">({p.steps.length} steps)</span>
              </button>
            );
          })}
        </div>

        {/* Orchestrator Actions + Session Token Unlock */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={isExecuting}
              onClick={() => setBuilderState({ open: true, mode: "new" })}
              className="px-3 py-1.5 rounded-xl text-xs font-mono bg-panel border border-line text-fg-2 hover:text-fg hover:border-line-strong cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5 text-hue-cyan" aria-hidden="true" />
              New Pipeline
            </button>

            <button
              type="button"
              disabled={isExecuting}
              onClick={() => setBuilderState({ open: true, mode: "clone" })}
              className="px-3 py-1.5 rounded-xl text-xs font-mono bg-panel border border-line text-fg-2 hover:text-fg hover:border-line-strong cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
            >
              <CopyPlus className="h-3.5 w-3.5 text-hue-cyan" aria-hidden="true" />
              Clone &amp; Customize
            </button>

            {currentPipeline.source === "custom" && (
              <>
                <button
                  type="button"
                  disabled={isExecuting}
                  onClick={() => setBuilderState({ open: true, mode: "edit" })}
                  className="px-3 py-1.5 rounded-xl text-xs font-mono bg-panel border border-line text-fg-2 hover:text-fg hover:border-line-strong cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
                >
                  <Edit3 className="h-3.5 w-3.5" aria-hidden="true" />
                  Edit
                </button>
                <button
                  type="button"
                  disabled={isExecuting}
                  onClick={handleDeletePipeline}
                  className="px-3 py-1.5 rounded-xl text-xs font-mono bg-rose-500/10 border border-rose-500/30 text-rose-300 hover:bg-rose-500/20 cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Delete
                </button>
              </>
            )}

            <button
              type="button"
              onClick={handleToggleHistory}
              className={`px-3 py-1.5 rounded-xl text-xs font-mono border cursor-pointer flex items-center gap-1.5 ${
                historyOpen
                  ? "bg-hue-cyan-tint/50 text-hue-cyan border-hue-cyan-line"
                  : "bg-panel border-line text-fg-2 hover:text-fg hover:border-line-strong"
              }`}
            >
              <History className="h-3.5 w-3.5" aria-hidden="true" />
              Run History
            </button>
          </div>

          {/* Session-only Bearer Token Unlock Bar */}
          <div className="flex items-center gap-1.5">
            {sessionToken ? (
              <div className="flex items-center gap-2 px-3 py-1 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-[11px] font-mono text-emerald-400">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Session Unlocked</span>
                <button
                  type="button"
                  onClick={handleClearToken}
                  className="ml-1 px-1.5 py-0.5 rounded bg-canvas border border-line text-fg-2 hover:text-fg cursor-pointer flex items-center gap-1"
                >
                  <Lock className="h-3 w-3" aria-hidden="true" />
                  Lock
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-1.5">
                <KeyRound className="h-3.5 w-3.5 text-fg-3" aria-hidden="true" />
                <input
                  type="password"
                  value={tokenDraft}
                  onChange={(e) => setTokenDraft(e.target.value)}
                  placeholder="Paste orchestrator Bearer token"
                  aria-label="Orchestrator Bearer token"
                  className="w-52 px-2.5 py-1.5 rounded-xl bg-canvas border border-line text-[11px] font-mono text-fg placeholder:text-fg-3 focus:outline-hidden focus:border-hue-cyan"
                />
                <button
                  type="button"
                  onClick={handleSaveToken}
                  disabled={!tokenDraft.trim()}
                  className="px-2.5 py-1.5 rounded-xl text-[11px] font-mono bg-panel border border-line text-fg-2 hover:text-fg hover:border-line-strong cursor-pointer disabled:opacity-50"
                >
                  Save Token
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Collapsible Run History Panel */}
      {historyOpen && (
        <RunHistoryPanel
          runs={runs}
          loading={runsLoading}
          error={runsError}
          selectedRunId={runId}
          onRefresh={() => void fetchRuns()}
          onSelectRun={(id) => void handleSelectRun(id)}
        />
      )}

      {/* Interactive Wave / Parallel-Lane DAG Canvas */}
      <PipelineDagCanvas
        pipeline={currentPipeline}
        stepStates={stepStates}
        isExecuting={isExecuting}
        runId={runId}
        onRetryFromStep={handleRetryFromStep}
      />

      {/* Task Dispatch & Dry-Run Controls */}
      <div className="p-5 rounded-2xl bg-panel border border-line shadow-xs space-y-4">
        <label
          htmlFor="pipeline-task-input"
          className="block text-xs font-mono text-fg-2 font-semibold"
        >
          Execution Task Prompt:
        </label>
        <textarea
          id="pipeline-task-input"
          rows={3}
          value={taskPrompt}
          disabled={isExecuting}
          onChange={(e) => setTaskPrompt(e.target.value)}
          placeholder="Enter prompt instruction to dispatch across the multi-agent pipeline..."
          className="w-full px-4 py-3 rounded-xl bg-canvas border border-line text-xs font-mono text-fg placeholder:text-fg-3 focus:outline-hidden focus:border-hue-cyan focus:ring-1 focus:ring-hue-cyan"
        />

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-4">
            <label className="inline-flex items-center gap-2 text-xs font-mono text-fg-2 cursor-pointer">
              <input
                type="checkbox"
                checked={dryRun}
                disabled={isExecuting}
                onChange={(e) => setDryRun(e.target.checked)}
                className="rounded border-line accent-emerald-400"
              />
              <span className={dryRun ? "text-emerald-400 font-semibold" : "text-amber-400 font-semibold"}>
                Dry-Run ($0.00 Preflight)
              </span>
            </label>

            <div className="text-[11px] text-fg-3 font-mono">
              {isExecuting ? (
                <span className="flex items-center gap-1.5 text-hue-cyan">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Streaming SSE DAG execution...
                </span>
              ) : dryRun ? (
                <span>Zero-cost preflight validates DAG waves and prompt variables</span>
              ) : (
                <span>Live execution invokes persona models via Gateway or Local CLI</span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {isExecuting ? (
              <button
                type="button"
                onClick={handleStopPipeline}
                className="px-4 py-2 rounded-xl text-xs font-mono bg-rose-500/20 text-rose-300 border border-rose-500/40 hover:bg-rose-500/30 transition-colors flex items-center gap-1.5 cursor-pointer font-bold"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Abort
              </button>
            ) : (
              <button
                type="button"
                onClick={() => void runStream()}
                disabled={!taskPrompt.trim()}
                className={`px-5 py-2.5 rounded-xl text-xs font-mono border transition-all flex items-center gap-2 cursor-pointer font-bold shadow-xs disabled:opacity-50 disabled:cursor-not-allowed ${
                  dryRun
                    ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/40 hover:bg-emerald-500/25"
                    : "bg-hue-cyan-tint/70 text-hue-cyan border-hue-cyan-line hover:bg-hue-cyan-tint hover:border-hue-cyan"
                }`}
              >
                <Play className="h-3.5 w-3.5 fill-current" />
                {dryRun ? "Run Dry-Run Preflight" : "Execute Live Pipeline"}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Terminal Drawer & Final Synthesized Output */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="p-4 rounded-2xl bg-canvas border border-line font-mono text-xs shadow-inner flex flex-col h-[280px]">
          <div className="flex items-center justify-between pb-2 mb-2 border-b border-line text-fg-3">
            <span className="flex items-center gap-1.5 text-hue-cyan font-bold">
              <Terminal className="h-3.5 w-3.5" />
              Live SSE Pipeline Stream
            </span>
            <span className="text-[10px]">{logs.length} events logged</span>
          </div>
          <div
            ref={terminalRef}
            className="flex-1 overflow-y-auto space-y-1 text-fg-2 text-[11px] leading-relaxed"
          >
            {logs.length === 0 ? (
              <div className="text-fg-3/60 italic py-8 text-center">
                Execution events and streamed stage tokens will appear here...
              </div>
            ) : (
              logs.map((log, i) => (
                <div key={i} className="whitespace-pre-wrap">
                  {log}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-panel border border-line font-mono text-xs shadow-xs flex flex-col h-[280px]">
          <div className="flex items-center justify-between pb-2 mb-2 border-b border-line text-fg-3">
            <span className="flex items-center gap-1.5 text-hue-emerald font-bold">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Final Pipeline Synthesis
            </span>
            {finalOutput && (
              <button
                type="button"
                onClick={handleCopyOutput}
                className="text-[10px] text-fg-2 hover:text-fg flex items-center gap-1 px-2 py-0.5 rounded border border-line hover:border-line-strong cursor-pointer"
              >
                {copied ? (
                  <Check className="h-3 w-3 text-emerald-400" />
                ) : (
                  <Copy className="h-3 w-3" />
                )}
                {copied ? "Copied!" : "Copy"}
              </button>
            )}
          </div>
          <div className="flex-1 overflow-y-auto text-fg text-[11px] leading-relaxed whitespace-pre-wrap">
            {finalOutput ? (
              finalOutput
            ) : (
              <div className="text-fg-3/60 italic py-8 text-center">
                {isExecuting
                  ? "Synthesizing output across pipeline stages..."
                  : "No final output yet. Run a Dry-Run Preflight or Live Pipeline to start."}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Pipeline Builder Modal */}
      {builderState.open && (
        <PipelineBuilderModal
          initialPipeline={currentPipeline}
          mode={builderState.mode}
          onClose={() => setBuilderState((prev) => ({ ...prev, open: false }))}
          onSave={handleSavePipeline}
        />
      )}
    </div>
  );
}
