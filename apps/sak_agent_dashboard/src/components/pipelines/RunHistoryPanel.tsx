"use client";

import React from "react";
import { AlertCircle, CheckCircle2, Clock, History, Loader2, RefreshCw } from "lucide-react";

import type { TeamRunSummary } from "./types";

interface RunHistoryPanelProps {
  runs: TeamRunSummary[];
  loading: boolean;
  error: string | null;
  selectedRunId: string | null;
  onRefresh: () => void;
  onSelectRun: (runId: string) => void;
}

export function RunHistoryPanel({
  runs,
  loading,
  error,
  selectedRunId,
  onRefresh,
  onSelectRun,
}: RunHistoryPanelProps) {
  return (
    <div className="p-4 rounded-2xl bg-panel border border-line shadow-xs space-y-3">
      <div className="flex items-center justify-between gap-2 border-b border-line pb-2">
        <div className="flex items-center gap-2 text-xs font-mono font-bold text-fg">
          <History className="h-4 w-4 text-hue-cyan" aria-hidden="true" />
          <span>Run Checkpoints &amp; History</span>
          <span className="text-[10px] font-normal text-fg-3">({runs.length})</span>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="px-2.5 py-1 rounded-lg text-[11px] font-mono bg-canvas border border-line text-fg-2 hover:text-fg cursor-pointer flex items-center gap-1 disabled:opacity-50"
        >
          <RefreshCw className={`h-3 w-3 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
          Refresh
        </button>
      </div>

      {error && (
        <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/40 text-[11px] font-mono text-rose-300 flex items-center gap-2">
          <AlertCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {loading && runs.length === 0 ? (
        <div className="py-6 text-center text-xs font-mono text-fg-3 flex items-center justify-center gap-2">
          <Loader2 className="h-3.5 w-3.5 animate-spin text-hue-cyan" aria-hidden="true" />
          Loading recent team runs...
        </div>
      ) : runs.length === 0 ? (
        <div className="py-6 text-center text-xs font-mono text-fg-3">
          No persisted team runs yet. Run a pipeline to create a resumable checkpoint.
        </div>
      ) : (
        <div className="space-y-1.5 max-h-60 overflow-y-auto">
          {runs.map((run) => {
            const isSelected = run.run_id === selectedRunId;
            const isSuccess = run.status === "completed";
            const isFailed = run.status === "failed";

            return (
              <button
                key={run.run_id}
                type="button"
                onClick={() => onSelectRun(run.run_id)}
                className={`w-full text-left px-3 py-2.5 rounded-xl border transition-all font-mono text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2 cursor-pointer ${
                  isSelected
                    ? "bg-hue-cyan-tint/40 border-hue-cyan-line text-fg"
                    : "bg-canvas/70 border-line hover:border-line-strong text-fg-2"
                }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  {isSuccess ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0" aria-hidden="true" />
                  ) : isFailed ? (
                    <AlertCircle className="h-3.5 w-3.5 text-rose-400 shrink-0" aria-hidden="true" />
                  ) : (
                    <Clock className="h-3.5 w-3.5 text-amber-400 shrink-0" aria-hidden="true" />
                  )}
                  <span className="font-semibold text-fg truncate">{run.run_id}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-panel border border-line text-hue-cyan">
                    {run.pipeline_name}
                  </span>
                  {run.dry_run && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-400">
                      dry-run
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-3 text-[10px] text-fg-3 shrink-0">
                  <span>
                    {run.steps_completed}/{run.steps_total} steps
                  </span>
                  <span>{run.total_duration_ms}ms</span>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
