"use client";

import React, { useMemo, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  Code2,
  Download,
  Plus,
  Save,
  Trash2,
  Upload,
  X,
} from "lucide-react";

import {
  BUILTIN_PIPELINE_NAMES,
  VALID_PERSONAS,
  exportPipelineYaml,
  parsePipelineImport,
  resolveDependencies,
  validatePipelineDraft,
} from "./dag-utils";
import type { PipelineDefinitionMeta, PipelineStepMeta } from "./types";

interface PipelineBuilderModalProps {
  initialPipeline: PipelineDefinitionMeta;
  mode: "new" | "edit" | "clone";
  onClose: () => void;
  onSave: (pipeline: PipelineDefinitionMeta) => Promise<{ ok: boolean; error?: string }>;
}

function buildInitialDraft(
  source: PipelineDefinitionMeta,
  mode: "new" | "edit" | "clone",
): PipelineDefinitionMeta {
  if (mode === "new") {
    return {
      name: "custom-workflow",
      description: "Custom multi-agent DAG pipeline",
      version: "1.0",
      source: "custom",
      fail_fast: true,
      steps_count: 1,
      steps: [
        {
          index: 0,
          name: "plan",
          persona: "sakthai",
          prompt_template: "Formulate an actionable plan for:\n\n{task}",
          output_key: "plan",
          max_iterations: 8,
          depends_on: [],
          continue_on_error: false,
        },
      ],
    };
  }

  const resolved = resolveDependencies(source.steps);
  const clonedSteps: PipelineStepMeta[] = source.steps.map((s, idx) => ({
    index: idx,
    name: s.name,
    persona: s.persona,
    prompt_template: s.prompt_template || "Process:\n\n{task}",
    output_key: s.output_key || s.name,
    max_iterations: s.max_iterations ?? 8,
    parallel_group: s.parallel_group ?? null,
    depends_on: mode === "clone" ? [...(resolved[s.name] ?? [])] : [...(s.depends_on ?? resolved[s.name] ?? [])],
    continue_on_error: Boolean(s.continue_on_error),
  }));

  const slug =
    mode === "clone"
      ? `${source.name.replace(/-custom$/, "")}-custom`
      : source.name;

  return {
    name: slug,
    description: source.description || "",
    version: source.version || "1.0",
    source: "custom",
    fail_fast: source.fail_fast !== false,
    steps_count: clonedSteps.length,
    steps: clonedSteps,
  };
}

export function PipelineBuilderModal({
  initialPipeline,
  mode,
  onClose,
  onSave,
}: PipelineBuilderModalProps) {
  const [draft, setDraft] = useState<PipelineDefinitionMeta>(() =>
    buildInitialDraft(initialPipeline, mode),
  );
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [showRawEditor, setShowRawEditor] = useState(false);
  const [rawText, setRawText] = useState("");
  const [rawError, setRawError] = useState<string | null>(null);

  const validation = useMemo(() => validatePipelineDraft(draft), [draft]);
  const collidesWithBuiltin = BUILTIN_PIPELINE_NAMES.has(draft.name.trim().toLowerCase());

  const updateStep = (idx: number, patch: Partial<PipelineStepMeta>) => {
    setDraft((prev) => {
      const nextSteps = prev.steps.map((s, i) => (i === idx ? { ...s, ...patch } : s));
      return { ...prev, steps: nextSteps, steps_count: nextSteps.length };
    });
  };

  const addStep = () => {
    setDraft((prev) => {
      const nextIdx = prev.steps.length;
      const lastStep = prev.steps[nextIdx - 1];
      const newStep: PipelineStepMeta = {
        index: nextIdx,
        name: `step_${nextIdx + 1}`,
        persona: "sakking",
        prompt_template: lastStep
          ? `Continue based on {${lastStep.output_key}} for:\n\n{task}`
          : "Execute task:\n\n{task}",
        output_key: `output_${nextIdx + 1}`,
        max_iterations: 8,
        depends_on: lastStep ? [lastStep.name] : [],
        continue_on_error: false,
      };
      const nextSteps = [...prev.steps, newStep];
      return { ...prev, steps: nextSteps, steps_count: nextSteps.length };
    });
  };

  const removeStep = (idx: number) => {
    setDraft((prev) => {
      if (prev.steps.length <= 1) return prev;
      const removedName = prev.steps[idx]?.name;
      const nextSteps = prev.steps
        .filter((_, i) => i !== idx)
        .map((s, i) => ({
          ...s,
          index: i,
          depends_on: (s.depends_on ?? []).filter((d) => d !== removedName),
        }));
      return { ...prev, steps: nextSteps, steps_count: nextSteps.length };
    });
  };

  const moveStep = (idx: number, delta: -1 | 1) => {
    setDraft((prev) => {
      const target = idx + delta;
      if (target < 0 || target >= prev.steps.length) return prev;
      const copy = [...prev.steps];
      const current = copy[idx];
      const swapped = copy[target];
      if (!current || !swapped) return prev;
      copy[idx] = swapped;
      copy[target] = current;
      const reindexed = copy.map((s, i) => ({ ...s, index: i }));
      return { ...prev, steps: reindexed, steps_count: reindexed.length };
    });
  };

  const toggleDependency = (stepIdx: number, depName: string) => {
    const step = draft.steps[stepIdx];
    if (!step) return;
    const current = new Set(step.depends_on ?? []);
    if (current.has(depName)) {
      current.delete(depName);
    } else {
      current.add(depName);
    }
    updateStep(stepIdx, { depends_on: Array.from(current) });
  };

  const appendVariableChip = (stepIdx: number, variableName: string) => {
    const step = draft.steps[stepIdx];
    if (!step) return;
    const existing = step.prompt_template ?? "";
    const spacer = existing.length > 0 && !existing.endsWith(" ") && !existing.endsWith("\n") ? " " : "";
    updateStep(stepIdx, { prompt_template: `${existing}${spacer}{${variableName}}` });
  };

  const handleOpenRaw = (format: "yaml" | "json") => {
    setRawError(null);
    setRawText(
      format === "yaml" ? exportPipelineYaml(draft) : JSON.stringify(draft, null, 2),
    );
    setShowRawEditor(true);
  };

  const handleApplyRaw = () => {
    try {
      const imported = parsePipelineImport(rawText);
      setDraft(imported);
      setRawError(null);
      setShowRawEditor(false);
    } catch (err: unknown) {
      setRawError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validation.valid || collidesWithBuiltin || saving) return;

    setSaving(true);
    setSaveError(null);
    try {
      const payload: PipelineDefinitionMeta = {
        ...draft,
        name: draft.name.trim(),
        source: "custom",
        steps_count: draft.steps.length,
        steps: draft.steps.map((s, idx) => ({
          ...s,
          index: idx,
          name: s.name.trim(),
          output_key: (s.output_key || s.name).trim(),
          depends_on: s.depends_on ?? [],
        })),
      };
      const result = await onSave(payload);
      if (result.ok) {
        onClose();
      } else {
        setSaveError(result.error || "Failed to save pipeline.");
      }
    } catch (err: unknown) {
      setSaveError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  };

  const title =
    mode === "new"
      ? "New Multi-Agent Pipeline"
      : mode === "clone"
        ? `Clone & Customize: ${initialPipeline.name}`
        : `Edit Pipeline: ${initialPipeline.name}`;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={title}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-xs p-4"
    >
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-4xl max-h-[90vh] flex flex-col rounded-2xl bg-panel border border-line-strong shadow-2xl overflow-hidden"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-line bg-canvas/60">
          <div>
            <h3 className="text-base font-bold font-display text-fg">{title}</h3>
            <p className="text-[11px] font-mono text-fg-3">
              Configure persona steps, DAG dependencies, and prompt variables. Saved atomically to ~/.sakthai/pipelines/
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close builder"
            className="p-1.5 rounded-lg text-fg-3 hover:text-fg hover:bg-panel cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Scrollable body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {/* Metadata row */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="builder-pipeline-slug"
                className="block text-xs font-mono font-semibold text-fg-2 mb-1"
              >
                Pipeline Slug
              </label>
              <input
                id="builder-pipeline-slug"
                type="text"
                value={draft.name}
                disabled={mode === "edit"}
                onChange={(e) => setDraft((prev) => ({ ...prev, name: e.target.value }))}
                placeholder="e.g. pr-security-sweep"
                className="w-full px-3 py-2 rounded-xl bg-canvas border border-line text-xs font-mono text-fg focus:outline-hidden focus:border-hue-cyan disabled:opacity-60"
              />
              {collidesWithBuiltin && (
                <p className="mt-1 text-[11px] font-mono text-rose-400">
                  Built-in pipeline names are immutable. Choose a custom slug.
                </p>
              )}
            </div>

            <div>
              <label
                htmlFor="builder-pipeline-desc"
                className="block text-xs font-mono font-semibold text-fg-2 mb-1"
              >
                Description
              </label>
              <input
                id="builder-pipeline-desc"
                type="text"
                value={draft.description}
                onChange={(e) => setDraft((prev) => ({ ...prev, description: e.target.value }))}
                placeholder="Brief summary of workflow purpose"
                className="w-full px-3 py-2 rounded-xl bg-canvas border border-line text-xs font-mono text-fg focus:outline-hidden focus:border-hue-cyan"
              />
            </div>
          </div>

          {/* Options & YAML/JSON tools */}
          <div className="flex flex-wrap items-center justify-between gap-3 py-2 border-y border-line/70">
            <label className="flex items-center gap-2 text-xs font-mono text-fg-2 cursor-pointer">
              <input
                type="checkbox"
                checked={draft.fail_fast !== false}
                onChange={(e) => setDraft((prev) => ({ ...prev, fail_fast: e.target.checked }))}
                className="rounded border-line accent-cyan-400"
              />
              <span>Fail-fast on wave error</span>
            </label>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => handleOpenRaw("yaml")}
                className="px-2.5 py-1.5 rounded-lg text-[11px] font-mono bg-canvas border border-line text-fg-2 hover:text-fg hover:border-line-strong cursor-pointer flex items-center gap-1.5"
              >
                <Download className="h-3 w-3" aria-hidden="true" />
                YAML Export / Import
              </button>
              <button
                type="button"
                onClick={() => handleOpenRaw("json")}
                className="px-2.5 py-1.5 rounded-lg text-[11px] font-mono bg-canvas border border-line text-fg-2 hover:text-fg hover:border-line-strong cursor-pointer flex items-center gap-1.5"
              >
                <Code2 className="h-3 w-3" aria-hidden="true" />
                JSON Export / Import
              </button>
            </div>
          </div>

          {/* YAML / JSON Raw Editor Drawer */}
          {showRawEditor && (
            <div className="p-4 rounded-xl bg-canvas border border-hue-cyan/40 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-hue-cyan font-semibold">
                  Import / Export YAML or JSON Spec
                </span>
                <button
                  type="button"
                  onClick={() => setShowRawEditor(false)}
                  className="text-[11px] font-mono text-fg-3 hover:text-fg cursor-pointer"
                >
                  Close
                </button>
              </div>
              <textarea
                rows={8}
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                className="w-full p-3 rounded-lg bg-panel border border-line text-[11px] font-mono text-fg focus:outline-hidden focus:border-hue-cyan"
              />
              {rawError && (
                <p className="text-[11px] font-mono text-rose-400">{rawError}</p>
              )}
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={handleApplyRaw}
                  className="px-3 py-1.5 rounded-lg text-xs font-mono bg-hue-cyan-tint/70 text-hue-cyan border border-hue-cyan-line hover:bg-hue-cyan-tint cursor-pointer flex items-center gap-1.5"
                >
                  <Upload className="h-3 w-3" aria-hidden="true" />
                  Apply Imported Spec
                </button>
              </div>
            </div>
          )}

          {/* Live Validation Summary */}
          {(validation.errors.length > 0 || validation.warnings.length > 0 || saveError) && (
            <div className="space-y-2">
              {saveError && (
                <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/50 text-xs font-mono text-rose-300 flex items-start gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
                  <span>{saveError}</span>
                </div>
              )}
              {validation.errors.length > 0 && (
                <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/40 text-xs font-mono text-rose-300 space-y-1">
                  {validation.errors.map((err, i) => (
                    <div key={i} className="flex items-start gap-2">
                      <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" aria-hidden="true" />
                      <span>{err}</span>
                    </div>
                  ))}
                </div>
              )}
              {validation.warnings.length > 0 && (
                <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/40 text-xs font-mono text-amber-300 space-y-1">
                  {validation.warnings.map((warn, i) => (
                    <div key={i} className="flex items-start gap-2">
                      <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" aria-hidden="true" />
                      <span>{warn}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Steps editor */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-fg-2">
                Pipeline Steps ({draft.steps.length} / 20)
              </h4>
              <button
                type="button"
                onClick={addStep}
                disabled={draft.steps.length >= 20}
                className="px-3 py-1.5 rounded-lg text-xs font-mono bg-hue-cyan-tint/60 text-hue-cyan border border-hue-cyan-line hover:bg-hue-cyan-tint cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                Add Step
              </button>
            </div>

            {draft.steps.map((step, idx) => {
              const otherSteps = draft.steps.filter((s) => s.name !== step.name);
              const availableChips = [
                "task",
                ...otherSteps
                  .filter((s) => (step.depends_on ?? []).includes(s.name))
                  .map((s) => s.output_key || s.name),
              ];

              return (
                <div
                  key={idx}
                  className="p-4 rounded-xl bg-canvas/70 border border-line space-y-3"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-mono font-bold text-hue-cyan">
                      Step #{idx + 1}
                    </span>
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => moveStep(idx, -1)}
                        disabled={idx === 0}
                        aria-label={`Move step ${step.name} up`}
                        className="p-1 rounded text-fg-3 hover:text-fg disabled:opacity-30 cursor-pointer"
                      >
                        <ArrowUp className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => moveStep(idx, 1)}
                        disabled={idx === draft.steps.length - 1}
                        aria-label={`Move step ${step.name} down`}
                        className="p-1 rounded text-fg-3 hover:text-fg disabled:opacity-30 cursor-pointer"
                      >
                        <ArrowDown className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => removeStep(idx)}
                        disabled={draft.steps.length <= 1}
                        aria-label={`Remove step ${step.name}`}
                        className="p-1 rounded text-rose-400 hover:bg-rose-500/15 disabled:opacity-30 cursor-pointer"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
                    <div>
                      <label className="block text-[10px] font-mono text-fg-3 mb-1">Step Name</label>
                      <input
                        type="text"
                        value={step.name}
                        onChange={(e) => updateStep(idx, { name: e.target.value })}
                        className="w-full px-2.5 py-1.5 rounded-lg bg-panel border border-line text-xs font-mono text-fg"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-mono text-fg-3 mb-1">Persona</label>
                      <select
                        value={step.persona}
                        onChange={(e) => updateStep(idx, { persona: e.target.value })}
                        className="w-full px-2.5 py-1.5 rounded-lg bg-panel border border-line text-xs font-mono text-fg"
                      >
                        {VALID_PERSONAS.map((p) => (
                          <option key={p} value={p}>
                            {p}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-[10px] font-mono text-fg-3 mb-1">Output Key</label>
                      <input
                        type="text"
                        value={step.output_key}
                        onChange={(e) => updateStep(idx, { output_key: e.target.value })}
                        className="w-full px-2.5 py-1.5 rounded-lg bg-panel border border-line text-xs font-mono text-fg"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-mono text-fg-3 mb-1">
                        Parallel Group
                      </label>
                      <input
                        type="text"
                        value={step.parallel_group ?? ""}
                        onChange={(e) =>
                          updateStep(idx, {
                            parallel_group: e.target.value.trim() || null,
                          })
                        }
                        placeholder="e.g. discovery"
                        className="w-full px-2.5 py-1.5 rounded-lg bg-panel border border-line text-xs font-mono text-fg placeholder:text-fg-3/60"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-mono text-fg-3 mb-1">Max Iterations</label>
                      <input
                        type="number"
                        min={1}
                        max={50}
                        value={step.max_iterations ?? 8}
                        onChange={(e) =>
                          updateStep(idx, {
                            max_iterations: Number.parseInt(e.target.value || "8", 10),
                          })
                        }
                        className="w-full px-2.5 py-1.5 rounded-lg bg-panel border border-line text-xs font-mono text-fg"
                      />
                    </div>
                  </div>

                  {/* Dependencies */}
                  {otherSteps.length > 0 && (
                    <div>
                      <span className="block text-[10px] font-mono text-fg-3 mb-1">
                        Depends On (share a Parallel Group on consecutive Wave-1 steps, or share an upstream parent to fan out)
                      </span>
                      <div className="flex flex-wrap gap-2">
                        {otherSteps.map((other) => {
                          const checked = (step.depends_on ?? []).includes(other.name);
                          return (
                            <label
                              key={other.name}
                              className={`px-2 py-1 rounded-lg border text-[11px] font-mono cursor-pointer flex items-center gap-1.5 ${
                                checked
                                  ? "bg-hue-cyan-tint/50 border-hue-cyan-line text-hue-cyan"
                                  : "bg-panel border-line text-fg-3"
                              }`}
                            >
                              <input
                                type="checkbox"
                                checked={checked}
                                onChange={() => toggleDependency(idx, other.name)}
                                className="accent-cyan-400"
                              />
                              <span>{other.name}</span>
                            </label>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* Prompt template + variable chips */}
                  <div>
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                      <span className="text-[10px] font-mono text-fg-3">Prompt Template</span>
                      <div className="flex flex-wrap items-center gap-1">
                        {availableChips.map((chip) => (
                          <button
                            key={chip}
                            type="button"
                            onClick={() => appendVariableChip(idx, chip)}
                            className="px-1.5 py-0.5 rounded bg-panel border border-line text-[10px] font-mono text-hue-cyan hover:border-hue-cyan cursor-pointer"
                          >
                            {`+{${chip}}`}
                          </button>
                        ))}
                      </div>
                    </div>
                    <textarea
                      rows={3}
                      value={step.prompt_template ?? ""}
                      onChange={(e) => updateStep(idx, { prompt_template: e.target.value })}
                      className="w-full p-2.5 rounded-lg bg-panel border border-line text-xs font-mono text-fg focus:outline-hidden focus:border-hue-cyan"
                    />
                  </div>

                  <label className="inline-flex items-center gap-2 text-[11px] font-mono text-fg-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(step.continue_on_error)}
                      onChange={(e) => updateStep(idx, { continue_on_error: e.target.checked })}
                      className="accent-cyan-400"
                    />
                    <span>Continue on error</span>
                  </label>
                </div>
              );
            })}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-4 border-t border-line bg-canvas/60">
          <span className="text-[11px] font-mono text-fg-3">
            {validation.valid && !collidesWithBuiltin
              ? `Valid DAG · ${validation.stages.length} execution wave(s)`
              : "Fix validation errors before saving"}
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl text-xs font-mono bg-panel border border-line text-fg-2 hover:text-fg cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!validation.valid || collidesWithBuiltin || saving}
              className="px-4 py-2 rounded-xl text-xs font-mono font-bold bg-hue-cyan-tint/70 text-hue-cyan border border-hue-cyan-line hover:bg-hue-cyan-tint cursor-pointer flex items-center gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Save className="h-3.5 w-3.5" aria-hidden="true" />
              {saving ? "Saving..." : "Save Pipeline"}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
