"use client";

import React, { useMemo, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  FastForward,
  GitBranch,
  Layers,
  Loader2,
  RotateCcw,
  Sparkles,
} from "lucide-react";

import { PersonaAvatar } from "@/components/PersonaAvatar";
import { computeExecutionWaves, resolveDependencies } from "./dag-utils";
import type { PipelineDefinitionMeta, StepExecutionState } from "./types";

const PERSONA_STYLES: Record<string, { bg: string; text: string; border: string; glow: string }> = {
  sakthai: {
    bg: "bg-amber-500/10",
    text: "text-amber-400",
    border: "border-amber-500/30",
    glow: "shadow-amber-500/20",
  },
  sakking: {
    bg: "bg-blue-500/10",
    text: "text-blue-400",
    border: "border-blue-500/30",
    glow: "shadow-blue-500/20",
  },
  saksee: {
    bg: "bg-cyan-500/10",
    text: "text-cyan-400",
    border: "border-cyan-500/30",
    glow: "shadow-cyan-500/20",
  },
  sakjules: {
    bg: "bg-violet-500/10",
    text: "text-violet-400",
    border: "border-violet-500/30",
    glow: "shadow-violet-500/20",
  },
  saksit: {
    bg: "bg-pink-500/10",
    text: "text-pink-400",
    border: "border-pink-500/30",
    glow: "shadow-pink-500/20",
  },
  saktan: {
    bg: "bg-emerald-500/10",
    text: "text-emerald-400",
    border: "border-emerald-500/30",
    glow: "shadow-emerald-500/20",
  },
};

interface PipelineDagCanvasProps {
  pipeline: PipelineDefinitionMeta;
  stepStates: Record<string, StepExecutionState>;
  isExecuting: boolean;
  runId: string | null;
  onRetryFromStep: (stepName: string) => void;
}

function WaveConnector({
  fromCount,
  toCount,
  active,
}: {
  fromCount: number;
  toCount: number;
  active: boolean;
}) {
  const height = Math.max(fromCount, toCount) * 80;
  const fromYs = Array.from({ length: fromCount }, (_, idx) => ((idx + 1) / (fromCount + 1)) * height);
  const toYs = Array.from({ length: toCount }, (_, idx) => ((idx + 1) / (toCount + 1)) * height);

  return (
    <div
      className="hidden md:flex items-center justify-center shrink-0 w-10"
      aria-hidden="true"
    >
      <svg
        width="40"
        height={Math.max(80, height)}
        viewBox={`0 0 40 ${Math.max(80, height)}`}
        className="overflow-visible"
      >
        {fromYs.map((fy, i) =>
          toYs.map((ty, j) => (
            <path
              key={`${i}-${j}`}
              d={`M 0 ${fy} C 20 ${fy}, 20 ${ty}, 36 ${ty}`}
              fill="none"
              stroke="currentColor"
              strokeWidth={active ? 2 : 1.5}
              strokeDasharray={active ? "4 3" : undefined}
              className={active ? "text-hue-cyan" : "text-line-strong"}
            />
          )),
        )}
        {toYs.map((ty, j) => (
          <polygon
            key={`arrow-${j}`}
            points={`34,${ty - 4} 40,${ty} 34,${ty + 4}`}
            fill="currentColor"
            className={active ? "text-hue-cyan" : "text-line-strong"}
          />
        ))}
      </svg>
    </div>
  );
}

export function PipelineDagCanvas({
  pipeline,
  stepStates,
  isExecuting,
  runId,
  onRetryFromStep,
}: PipelineDagCanvasProps) {
  const [expandedSteps, setExpandedSteps] = useState<Record<string, boolean>>({});

  const { waves, resolvedDeps, dagError } = useMemo(() => {
    try {
      const deps = resolveDependencies(pipeline.steps);
      const computed = computeExecutionWaves(pipeline.steps);
      return { waves: computed, resolvedDeps: deps, dagError: null as string | null };
    } catch (err: unknown) {
      return {
        waves: pipeline.steps.map((s) => [s]),
        resolvedDeps: {} as Record<string, string[]>,
        dagError: err instanceof Error ? err.message : String(err),
      };
    }
  }, [pipeline.steps]);

  const toggleExpanded = (stepName: string) => {
    setExpandedSteps((prev) => ({ ...prev, [stepName]: !prev[stepName] }));
  };

  return (
    <div className="p-5 sm:p-6 rounded-2xl bg-panel border border-line/80 shadow-xs relative overflow-hidden">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
        <div className="flex items-center gap-2 text-xs font-mono text-fg-2">
          <Sparkles className="h-4 w-4 text-hue-cyan shrink-0" aria-hidden="true" />
          <span>
            Interactive Stage DAG: <strong>{pipeline.name}</strong>
          </span>
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-canvas border border-line text-fg-3">
            {waves.length} {waves.length === 1 ? "wave" : "waves"}
          </span>
          {pipeline.source === "custom" && (
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-hue-violet/15 border border-hue-violet/40 text-hue-violet font-semibold">
              custom
            </span>
          )}
        </div>
        <span className="text-[11px] text-fg-3 font-mono">{pipeline.description}</span>
      </div>

      {dagError && (
        <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/40 text-xs font-mono text-rose-300 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>DAG layout warning: {dagError}</span>
        </div>
      )}

      {/* Horizontal Wave / Parallel Lane Canvas */}
      <div className="overflow-x-auto pb-2">
        <div className="flex flex-col md:flex-row items-stretch md:items-center gap-3 md:gap-0 min-w-0">
          {waves.map((wave, waveIdx) => {
            const isParallelWave = wave.length > 1;
            const nextWave = waves[waveIdx + 1];
            const waveActive = wave.some((s) => {
              const st = stepStates[s.name]?.status;
              return st === "running" || st === "completed" || st === "cached";
            });

            return (
              <React.Fragment key={`wave-${waveIdx}`}>
                <div
                  data-testid={`dag-wave-${waveIdx}`}
                  className={`flex-1 min-w-[230px] flex flex-col gap-3 ${
                    isParallelWave
                      ? "p-3 rounded-2xl border border-dashed border-hue-cyan/40 bg-canvas/40"
                      : ""
                  }`}
                >
                  <div className="flex items-center justify-between px-1 text-[10px] font-mono uppercase tracking-wider text-fg-3">
                    <span className="flex items-center gap-1.5">
                      {isParallelWave ? (
                        <>
                          <GitBranch className="h-3 w-3 text-hue-cyan" aria-hidden="true" />
                          <span className="text-hue-cyan font-semibold">
                            Wave {waveIdx + 1} · Parallel Lane ({wave.length})
                          </span>
                        </>
                      ) : (
                        <>
                          <Layers className="h-3 w-3" aria-hidden="true" />
                          <span>Wave {waveIdx + 1}</span>
                        </>
                      )}
                    </span>
                  </div>

                  {wave.map((step) => {
                    const state: StepExecutionState = stepStates[step.name] ?? {
                      index: step.index,
                      name: step.name,
                      persona: step.persona,
                      output_key: step.output_key,
                      status: "idle",
                      output: "",
                      tokens: [],
                    };
                    const personaStyle = PERSONA_STYLES[step.persona] ?? PERSONA_STYLES.sakthai;
                    const deps = resolvedDeps[step.name] ?? [];
                    const isRunning = state.status === "running";
                    const isCompleted = state.status === "completed";
                    const isCached = state.status === "cached";
                    const isFailed = state.status === "failed";
                    const isSkipped = state.status === "skipped";
                    const isExpanded = Boolean(expandedSteps[step.name]);
                    const previewText = state.output || state.tokens.join("");

                    return (
                      <div
                        key={step.name}
                        data-testid={`dag-node-${step.name}`}
                        className={`relative p-4 rounded-xl border transition-all duration-200 flex flex-col justify-between gap-2.5 ${
                          isRunning
                            ? `bg-panel border-hue-cyan shadow-md ring-2 ring-hue-cyan/35 ${personaStyle.glow}`
                            : isCompleted
                              ? "bg-panel/95 border-emerald-500/50 shadow-xs"
                              : isCached
                                ? "bg-panel/90 border-cyan-500/40 shadow-xs"
                                : isFailed
                                  ? "bg-panel/95 border-rose-500/60 shadow-xs"
                                  : isSkipped
                                    ? "bg-panel/30 border-line/60 opacity-75"
                                    : "bg-panel/50 border-line"
                        }`}
                      >
                        {/* Header row */}
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2 min-w-0">
                            <PersonaAvatar name={step.persona} size={24} />
                            <span
                              className={`text-[10px] font-mono px-2 py-0.5 rounded-full border uppercase tracking-wider font-bold ${personaStyle.bg} ${personaStyle.text} ${personaStyle.border}`}
                            >
                              {step.persona}
                            </span>
                          </div>
                          <span className="text-[10px] font-mono text-fg-3">
                            #{String(step.index + 1).padStart(2, "0")}
                          </span>
                        </div>

                        {/* Step title & output variable */}
                        <div>
                          <h4 className="text-sm font-bold font-display text-fg tracking-tight">
                            {step.name}
                          </h4>
                          <div className="flex flex-wrap items-center gap-1.5 mt-1 text-[10px] font-mono text-fg-3">
                            <span className="px-1.5 py-0.5 rounded bg-canvas border border-line text-fg-2">
                              {`{${step.output_key}}`}
                            </span>
                            {deps.map((dep) => (
                              <span
                                key={dep}
                                className="px-1.5 py-0.5 rounded bg-canvas/70 border border-line/60 text-fg-3"
                              >
                                {`← ${dep}`}
                              </span>
                            ))}
                          </div>
                        </div>

                        {/* Error banner if failed */}
                        {isFailed && state.error && (
                          <div className="p-2 rounded-lg bg-rose-500/10 border border-rose-500/30 text-[10px] font-mono text-rose-300 break-words">
                            {state.error}
                          </div>
                        )}

                        {/* Expandable output preview */}
                        {previewText && (
                          <div className="border-t border-line/50 pt-2">
                            <button
                              type="button"
                              onClick={() => toggleExpanded(step.name)}
                              className="w-full flex items-center justify-between text-[10px] font-mono text-fg-3 hover:text-fg cursor-pointer"
                            >
                              <span>{isExpanded ? "Hide output" : "Inspect output"}</span>
                              {isExpanded ? (
                                <ChevronUp className="h-3 w-3" aria-hidden="true" />
                              ) : (
                                <ChevronDown className="h-3 w-3" aria-hidden="true" />
                              )}
                            </button>
                            {isExpanded && (
                              <pre className="mt-1.5 p-2 rounded-lg bg-canvas border border-line text-[10px] font-mono text-fg-2 max-h-32 overflow-y-auto whitespace-pre-wrap break-words">
                                {previewText}
                              </pre>
                            )}
                          </div>
                        )}

                        {/* Footer: status, metrics, Retry from here */}
                        <div className="flex items-center justify-between gap-2 pt-2 border-t border-line/60 text-[11px] font-mono">
                          <div className="flex items-center gap-1.5">
                            {isRunning && (
                              <>
                                <Loader2 className="h-3.5 w-3.5 animate-spin text-hue-cyan" />
                                <span className="text-hue-cyan font-bold">Running</span>
                              </>
                            )}
                            {isCompleted && (
                              <>
                                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                                <span className="text-emerald-400 font-bold">Done</span>
                              </>
                            )}
                            {isCached && (
                              <>
                                <FastForward className="h-3.5 w-3.5 text-cyan-400" />
                                <span className="text-cyan-400 font-bold">Cached</span>
                              </>
                            )}
                            {isFailed && (
                              <>
                                <AlertCircle className="h-3.5 w-3.5 text-rose-400" />
                                <span className="text-rose-400 font-bold">Failed</span>
                              </>
                            )}
                            {isSkipped && (
                              <>
                                <FastForward className="h-3.5 w-3.5 text-fg-3" />
                                <span className="text-fg-3 font-semibold">Skipped</span>
                              </>
                            )}
                            {state.status === "idle" && (
                              <>
                                <span className="h-2 w-2 rounded-full bg-line-strong inline-block" />
                                <span className="text-fg-3">Idle</span>
                              </>
                            )}
                          </div>

                          <div className="flex items-center gap-2">
                            {state.duration_ms !== undefined && (
                              <span className="text-[10px] text-fg-3 flex items-center gap-1">
                                <Clock className="h-3 w-3" aria-hidden="true" />
                                {state.duration_ms}ms
                              </span>
                            )}
                            {runId && !isExecuting && (
                              <button
                                type="button"
                                onClick={() => onRetryFromStep(step.name)}
                                className="px-2 py-0.5 rounded-md text-[10px] bg-hue-cyan-tint/50 text-hue-cyan border border-hue-cyan-line/60 hover:bg-hue-cyan-tint cursor-pointer flex items-center gap-1"
                                title={`Resume run ${runId} from step ${step.name}`}
                              >
                                <RotateCcw className="h-2.5 w-2.5" aria-hidden="true" />
                                Retry from here
                              </button>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {nextWave && (
                  <WaveConnector
                    fromCount={wave.length}
                    toCount={nextWave.length}
                    active={waveActive}
                  />
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>
    </div>
  );
}
