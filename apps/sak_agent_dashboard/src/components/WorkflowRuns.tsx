"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  Archive,
  CheckCircle2,
  CircleDashed,
  GitBranch,
  Info,
  Loader2,
  Trash2,
  X,
  XCircle,
} from "lucide-react";

import type { WorkflowRunDetail, WorkflowRunSummary } from "@/lib/contracts.generated";
import Drawer from "./Drawer";

export type BulkWorkflowStatus = "completed" | "failed" | "running" | "pending" | "skipped";

const BULK_STATUS_OPTIONS: { value: BulkWorkflowStatus; label: string }[] = [
  { value: "completed", label: "Completed" },
  { value: "failed", label: "Failed" },
  { value: "running", label: "Running" },
  { value: "pending", label: "Pending" },
  { value: "skipped", label: "Skipped" },
];

interface WorkflowRunsProps {
  runs: WorkflowRunSummary[];
  onRunSelect: (runId: string | null) => void;
  /** The open run's id, owned by the page because it lives in the URL. */
  openRunId: string | null;
  /**
   * True when a persona filter is active. Workflow runs record no persona, so
   * this panel cannot honour it — and says so rather than letting the filter in
   * the topbar imply these rows were narrowed.
   */
  familyWide?: boolean;
  detail: WorkflowRunDetail | null;
  isLoadingDetail?: boolean;
  /** Optional bulk status update handler wired by the host page. */
  onBulkStatusUpdate?: (runIds: string[], status: BulkWorkflowStatus) => Promise<void> | void;
  /** Optional bulk archive handler wired by the host page. */
  onBulkArchive?: (runIds: string[]) => Promise<void> | void;
  /** Optional bulk delete handler wired by the host page. */
  onBulkDelete?: (runIds: string[]) => Promise<void> | void;
}

/** Statuses arrive lowercased from both sources — see the contract. */
const STATUS_STYLES: Record<string, { classes: string; icon: React.ReactNode }> = {
  completed: {
    classes: "bg-hue-emerald/10 text-hue-emerald border-hue-emerald-line/30",
    icon: <CheckCircle2 className="h-3 w-3" aria-hidden />,
  },
  failed: {
    classes: "bg-hue-rose/10 text-hue-rose border-hue-rose-line/30",
    icon: <XCircle className="h-3 w-3" aria-hidden />,
  },
  running: {
    classes: "bg-hue-cyan/10 text-hue-cyan border-hue-cyan-line/30",
    icon: <Loader2 className="h-3 w-3 animate-spin" aria-hidden />,
  },
  pending: {
    classes: "bg-raised/80 text-fg-3 border-line-strong",
    icon: <CircleDashed className="h-3 w-3" aria-hidden />,
  },
  skipped: {
    classes: "bg-panel/80 text-fg-4 border-line",
    icon: <CircleDashed className="h-3 w-3" aria-hidden />,
  },
  archived: {
    classes: "bg-panel/80 text-fg-4 border-line",
    icon: <Archive className="h-3 w-3" aria-hidden />,
  },
};

function StatusPill({ status }: { status: string }) {
  const style = STATUS_STYLES[status] ?? STATUS_STYLES.pending;
  const label = status || "unknown";
  return (
    <span
      title={`Workflow run status: ${label}`}
      aria-label={`Status: ${label}`}
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono border ${style.classes}`}
    >
      {style.icon}
      {label}
    </span>
  );
}

function duration(seconds: number | null): string {
  if (seconds === null) return "—";
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  return `${Math.floor(seconds / 60)}m ${Math.round(seconds % 60)}s`;
}

function started(iso: string | null): string {
  if (!iso) return "—";
  return iso.replace("T", " ").slice(0, 19);
}

export function WorkflowRuns({
  runs,
  onRunSelect,
  openRunId,
  familyWide = false,
  detail,
  isLoadingDetail = false,
  onBulkStatusUpdate,
  onBulkArchive,
  onBulkDelete,
}: WorkflowRunsProps) {
  const open = (runId: string) => onRunSelect(runId);
  const close = () => onRunSelect(null);

  const [selectedIds, setSelectedIds] = useState<Set<string>>(() => new Set());
  const [targetStatus, setTargetStatus] = useState<BulkWorkflowStatus>("completed");
  const [pendingAction, setPendingAction] = useState<"status" | "archive" | "delete" | null>(null);
  const [confirmDeleteOpen, setConfirmDeleteOpen] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const selectAllRef = useRef<HTMLInputElement>(null);
  const cancelDeleteRef = useRef<HTMLButtonElement>(null);

  const visibleRunIds = useMemo(() => new Set(runs.map((r) => r.run_id)), [runs]);
  const selectedRuns = useMemo(
    () => runs.filter((r) => selectedIds.has(r.run_id)),
    [runs, selectedIds],
  );
  const selectedList = useMemo(
    () => Array.from(selectedIds).filter((id) => visibleRunIds.has(id)),
    [selectedIds, visibleRunIds],
  );
  const selectedCount = selectedList.length;
  const allSelected = runs.length > 0 && selectedCount === runs.length;
  const someSelected = selectedCount > 0 && selectedCount < runs.length;

  useEffect(() => {
    if (selectAllRef.current) {
      selectAllRef.current.indeterminate = someSelected;
    }
  }, [someSelected]);

  useEffect(() => {
    if (!confirmDeleteOpen) return;
    const previousFocus = document.activeElement as HTMLElement | null;
    cancelDeleteRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && pendingAction !== "delete") {
        event.preventDefault();
        event.stopPropagation();
        setConfirmDeleteOpen(false);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      previousFocus?.focus();
    };
  }, [confirmDeleteOpen, pendingAction]);

  const toggleAll = () => {
    setActionError(null);
    if (allSelected) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(runs.map((r) => r.run_id)));
    }
  };

  const toggleOne = (runId: string) => {
    setActionError(null);
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(runId)) next.delete(runId);
      else next.add(runId);
      return next;
    });
  };

  const clearSelection = () => {
    setActionError(null);
    setSelectedIds(new Set());
  };

  const handleBulkStatus = async () => {
    if (selectedCount === 0 || pendingAction) return;
    setPendingAction("status");
    setActionError(null);
    try {
      if (onBulkStatusUpdate) {
        await onBulkStatusUpdate(selectedList, targetStatus);
      } else {
        const res = await fetch("/api/workflows", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "update_status",
            run_ids: selectedList,
            status: targetStatus,
          }),
        });
        if (!res.ok) {
          throw new Error(`Status update failed (${res.status})`);
        }
      }
      setSelectedIds(new Set());
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Failed to update status");
    } finally {
      setPendingAction(null);
    }
  };

  const handleBulkArchive = async () => {
    if (selectedCount === 0 || pendingAction) return;
    setPendingAction("archive");
    setActionError(null);
    try {
      if (onBulkArchive) {
        await onBulkArchive(selectedList);
      } else {
        const res = await fetch("/api/workflows", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "archive",
            run_ids: selectedList,
          }),
        });
        if (!res.ok) {
          throw new Error(`Archive failed (${res.status})`);
        }
      }
      setSelectedIds(new Set());
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Failed to archive runs");
    } finally {
      setPendingAction(null);
    }
  };

  const handleBulkDelete = async () => {
    if (selectedCount === 0 || pendingAction) return;
    setPendingAction("delete");
    setActionError(null);
    try {
      if (onBulkDelete) {
        await onBulkDelete(selectedList);
      } else {
        const res = await fetch("/api/workflows", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "delete",
            run_ids: selectedList,
          }),
        });
        if (!res.ok) {
          throw new Error(`Delete failed (${res.status})`);
        }
      }
      setConfirmDeleteOpen(false);
      setSelectedIds(new Set());
    } catch (err: unknown) {
      setConfirmDeleteOpen(false);
      setActionError(err instanceof Error ? err.message : "Failed to delete runs");
    } finally {
      setPendingAction(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold font-display text-fg tracking-tight flex items-center gap-2">
            <GitBranch className="h-5 w-5 text-hue-violet" aria-hidden />
            Workflow Runs
          </h3>
          <p className="text-xs text-fg-3 mt-0.5">
            DAG executions from{" "}
            <code className="text-fg-2">~/.sakthai/workflow_runs/</code>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {familyWide && (
            <span
              data-testid="workflows-family-wide"
              title="agent_workflow records no persona, so these runs cannot be attributed to one."
              className="inline-flex items-center gap-1.5 rounded-full border border-hue-amber-line bg-hue-amber-tint/40 px-3 py-1 font-mono text-xs text-hue-amber"
            >
              <Info className="h-3 w-3" aria-hidden />
              Not filtered by persona
            </span>
          )}
          <span
            role="status"
            aria-label={`${runs.length} workflow ${runs.length === 1 ? "run" : "runs"} recorded`}
            title={`Total workflow runs recorded: ${runs.length}`}
            className="text-xs font-mono tabular-nums px-3 py-1 rounded-full bg-panel border border-line text-hue-violet"
          >
            {runs.length} {runs.length === 1 ? "run" : "runs"}
          </span>
        </div>
      </div>

      {selectedCount > 0 && (
        <div
          role="region"
          aria-label="Bulk workflow actions"
          data-testid="workflow-bulk-toolbar"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-accent/30 bg-panel/90 px-4 py-2.5 text-xs shadow-sm backdrop-blur-xl"
        >
          <div className="flex items-center gap-3">
            <span className="font-mono font-semibold tabular-nums text-fg">
              {selectedCount} selected
            </span>
            <button
              type="button"
              onClick={clearSelection}
              disabled={pendingAction !== null}
              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-fg-3 hover:bg-raised hover:text-fg transition-colors whitespace-nowrap shrink-0 disabled:opacity-50 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
              Clear
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5">
              <label htmlFor="bulk-workflow-status" className="sr-only">
                Bulk status
              </label>
              <select
                id="bulk-workflow-status"
                aria-label="Bulk status"
                value={targetStatus}
                onChange={(e) => setTargetStatus(e.target.value as BulkWorkflowStatus)}
                disabled={pendingAction !== null}
                className="rounded-lg border border-line-strong bg-sunken px-2.5 py-1.5 font-mono text-xs text-fg focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-50"
              >
                {BULK_STATUS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => void handleBulkStatus()}
                disabled={pendingAction !== null}
                className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-raised px-3 py-1.5 font-medium text-fg hover:border-accent/60 hover:text-accent transition-colors whitespace-nowrap shrink-0 disabled:opacity-50 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
              >
                {pendingAction === "status" ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                    Updating…
                  </>
                ) : (
                  "Apply Status"
                )}
              </button>
            </div>

            <button
              type="button"
              onClick={() => void handleBulkArchive()}
              disabled={pendingAction !== null}
              className="inline-flex items-center gap-1.5 rounded-lg border border-hue-amber-line/40 bg-hue-amber/10 px-3 py-1.5 font-medium text-hue-amber hover:bg-hue-amber/20 transition-colors whitespace-nowrap shrink-0 disabled:opacity-50 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
            >
              {pendingAction === "archive" ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  Archiving…
                </>
              ) : (
                <>
                  <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                  Archive Selected
                </>
              )}
            </button>

            <button
              type="button"
              onClick={() => {
                setActionError(null);
                setConfirmDeleteOpen(true);
              }}
              disabled={pendingAction !== null}
              className="inline-flex items-center gap-1.5 rounded-lg border border-hue-rose-line/50 bg-hue-rose/10 px-3 py-1.5 font-medium text-hue-rose hover:bg-hue-rose/20 transition-colors whitespace-nowrap shrink-0 disabled:opacity-50 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
            >
              {pendingAction === "delete" ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  Deleting…
                </>
              ) : (
                <>
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Delete Selected
                </>
              )}
            </button>
          </div>
        </div>
      )}

      {actionError && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-xl border border-hue-rose-line/40 bg-hue-rose-tint/30 px-3.5 py-2 text-xs text-hue-rose"
        >
          <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{actionError}</span>
        </div>
      )}

      <div className="glass-panel rounded-2xl bg-panel/80 border border-line/80 backdrop-blur-xl overflow-hidden shadow-xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead className="bg-sunken/80 text-fg-3 border-b border-line/80 uppercase text-[10px] tracking-wider">
              <tr>
                <th className="w-10 px-4 py-3">
                  <input
                    ref={selectAllRef}
                    type="checkbox"
                    checked={allSelected}
                    disabled={runs.length === 0 || pendingAction !== null}
                    onChange={toggleAll}
                    aria-label="Select all workflow runs"
                    title="Select all workflow runs"
                    className="h-4 w-4 rounded border-line-strong bg-sunken text-accent cursor-pointer accent-cyan-400 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-40 disabled:cursor-not-allowed"
                  />
                </th>
                <th className="px-5 py-3">Workflow</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3">Started</th>
                <th className="px-5 py-3 text-right">Duration</th>
                <th className="px-5 py-3 text-right">Steps</th>
                <th className="px-5 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-line/60 text-fg-2">
              {runs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-5 py-8 text-center">
                    <div className="flex flex-col items-center justify-center gap-2 font-sans">
                      <GitBranch className="h-6 w-6 text-fg-4/80" aria-hidden />
                      <p className="text-fg-4 text-xs">
                        No workflow runs recorded yet.
                      </p>
                    </div>
                  </td>
                </tr>
              ) : (
                runs.map((run) => {
                  const isOpen = run.run_id === openRunId;
                  const isChecked = selectedIds.has(run.run_id);
                  const label = `View steps for ${run.workflow_name || run.run_id}`;
                  const selectLabel = `Select workflow run ${run.workflow_name || run.run_id}`;
                  return (
                    <tr
                      key={run.run_id}
                      aria-selected={isOpen}
                      data-checked={isChecked ? "true" : undefined}
                      onClick={() => open(run.run_id)}
                      title={label}
                      className={`cursor-pointer transition-colors ${
                        isOpen
                          ? "bg-raised/80 font-medium"
                          : isChecked
                            ? "bg-accent/5 hover:bg-raised/60"
                            : "hover:bg-raised/60"
                      }`}
                    >
                      <td
                        className="w-10 px-4 py-3.5"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <input
                          type="checkbox"
                          checked={isChecked}
                          disabled={pendingAction !== null}
                          onChange={() => toggleOne(run.run_id)}
                          aria-label={selectLabel}
                          title={selectLabel}
                          className="h-4 w-4 rounded border-line-strong bg-sunken text-accent cursor-pointer accent-cyan-400 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-40"
                        />
                      </td>
                      <td className="px-5 py-3.5">
                        <span className="font-bold text-fg">{run.workflow_name || "—"}</span>
                        <span className="block text-[10px] text-fg-4">{run.run_id}</span>
                      </td>
                      <td className="px-5 py-3.5">
                        <StatusPill status={run.status} />
                      </td>
                      <td
                        title={`Started: ${started(run.started_at)}`}
                        className="px-5 py-3.5 text-fg-4 text-[11px] tabular-nums whitespace-nowrap"
                      >
                        {started(run.started_at)}
                      </td>
                      <td
                        title={`Execution duration: ${duration(run.duration_seconds)}`}
                        className="px-5 py-3.5 text-right tabular-nums text-fg-2"
                      >
                        {duration(run.duration_seconds)}
                      </td>
                      <td
                        title={`Step count: ${run.step_count} total${run.failed_steps > 0 ? `, ${run.failed_steps} failed` : ""}`}
                        className="px-5 py-3.5 text-right tabular-nums"
                      >
                        <span className="text-fg-2">{run.step_count}</span>
                        {run.failed_steps > 0 && (
                          <span className="text-hue-rose"> ({run.failed_steps} failed)</span>
                        )}
                      </td>
                      <td className="px-5 py-3.5 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            open(run.run_id);
                          }}
                          aria-label={label}
                          title={label}
                          className="text-[11px] px-2.5 py-1 rounded-lg bg-raised border border-line-strong text-hue-violet hover:border-hue-violet-line/60 transition-colors whitespace-nowrap shrink-0 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
                        >
                          Steps
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {confirmDeleteOpen && selectedCount > 0 && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          data-testid="workflow-delete-dialog"
        >
          <button
            type="button"
            aria-label="Close confirmation dialog"
            onClick={() => {
              if (pendingAction !== "delete") setConfirmDeleteOpen(false);
            }}
            className="absolute inset-0 h-full w-full bg-canvas/75 backdrop-blur-xs focus:outline-hidden"
          />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="workflow-delete-dialog-title"
            className="relative z-10 w-full max-w-md rounded-2xl border border-hue-rose-line/40 bg-panel p-5 shadow-glass space-y-4"
          >
            <div className="flex items-start justify-between gap-3 border-b border-line pb-3">
              <div className="flex items-center gap-2">
                <Trash2 className="h-4 w-4 shrink-0 text-hue-rose" aria-hidden="true" />
                <h4
                  id="workflow-delete-dialog-title"
                  className="font-display text-sm font-bold text-fg"
                >
                  Confirm Permanent Deletion
                </h4>
              </div>
              <button
                type="button"
                onClick={() => setConfirmDeleteOpen(false)}
                disabled={pendingAction === "delete"}
                aria-label="Close confirmation dialog"
                className="rounded-lg p-1 text-fg-3 hover:bg-raised hover:text-fg transition-colors disabled:opacity-50 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>

            <p className="text-xs leading-relaxed text-fg-2">
              Are you sure you want to permanently remove{" "}
              <span className="font-mono font-semibold tabular-nums text-fg">
                {selectedCount}
              </span>{" "}
              selected workflow {selectedCount === 1 ? "run" : "runs"}? This action cannot be
              undone.
            </p>

            <ul className="max-h-36 space-y-1.5 overflow-y-auto rounded-xl border border-line bg-sunken/70 p-3 font-mono text-[11px] text-fg-2">
              {selectedRuns.slice(0, 5).map((run) => (
                <li key={run.run_id} className="flex items-center justify-between gap-2">
                  <span className="truncate font-semibold text-fg">
                    {run.workflow_name || "—"}
                  </span>
                  <span className="shrink-0 text-fg-4">{run.run_id}</span>
                </li>
              ))}
              {selectedRuns.length > 5 && (
                <li className="pt-1 text-fg-4 tabular-nums">
                  + {selectedRuns.length - 5} more{" "}
                  {selectedRuns.length - 5 === 1 ? "run" : "runs"}
                </li>
              )}
            </ul>

            <div className="flex items-center justify-end gap-2 border-t border-line pt-3">
              <button
                ref={cancelDeleteRef}
                type="button"
                onClick={() => setConfirmDeleteOpen(false)}
                disabled={pendingAction === "delete"}
                className="rounded-lg border border-line-strong bg-raised px-4 py-2 text-xs font-medium text-fg-2 hover:text-fg transition-colors whitespace-nowrap shrink-0 disabled:opacity-50 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => void handleBulkDelete()}
                disabled={pendingAction === "delete"}
                className="inline-flex items-center gap-1.5 rounded-lg border border-hue-rose-line/50 bg-hue-rose/15 px-4 py-2 text-xs font-semibold text-hue-rose hover:bg-hue-rose/25 transition-colors whitespace-nowrap shrink-0 disabled:opacity-50 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
              >
                {pendingAction === "delete" ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                    Deleting…
                  </>
                ) : (
                  <>
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Delete Permanently
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {openRunId && (
        <Drawer
          title={detail?.summary.workflow_name ?? openRunId}
          subtitle={openRunId}
          icon={<GitBranch className="h-4 w-4 text-hue-violet" aria-hidden="true" />}
          onClose={close}
          data-testid="workflow-drawer"
        >
          <div className="space-y-3 font-mono text-xs">
            {isLoadingDetail ? (
              <p className="text-fg-4 italic">Loading steps…</p>
            ) : !detail ? (
              <p className="text-fg-4 italic">This run could not be loaded.</p>
            ) : detail.steps.length === 0 ? (
              <p className="text-fg-4 italic">This run recorded no steps.</p>
            ) : (
              detail.steps.map((step) => (
                <div
                  key={step.step_id}
                  className="p-3 rounded-xl bg-sunken/60 border border-line space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-fg">{step.step_id || "—"}</span>
                    <StatusPill status={step.status} />
                  </div>
                  <div className="flex items-center gap-4 text-[11px] tabular-nums text-fg-4">
                    <span title={`Step duration: ${duration(step.duration_seconds)}`}>
                      {duration(step.duration_seconds)}
                    </span>
                    <span
                      title={`Execution attempts: ${step.attempts} (${step.attempts === 1 ? "initial attempt" : `${step.attempts} attempts`})`}
                    >
                      {step.attempts} {step.attempts === 1 ? "attempt" : "attempts"}
                    </span>
                  </div>
                  {step.error && (
                    <div
                      role="alert"
                      aria-label="Step execution error"
                      title={`Step error: ${step.error}`}
                      className="flex items-start gap-1.5 rounded-lg border border-hue-rose-line/30 bg-hue-rose-tint/20 px-2.5 py-1.5 text-xs text-hue-rose"
                    >
                      <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-hue-rose" aria-hidden="true" />
                      <p className="font-sans wrap-break-word">{step.error}</p>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </Drawer>
      )}
    </div>
  );
}

export default WorkflowRuns;
