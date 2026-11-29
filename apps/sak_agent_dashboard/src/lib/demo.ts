/**
 * The one demo dataset.
 *
 * This previously existed three times — in `lib/sakthai.ts` (`benchmarkScore:
 * 0.96`), in `app/page.tsx` as `defaultPersonas` (`benchmarkScore: 96.5`), and
 * again inline in `src/tests/api.test.ts` — with the same field on two
 * different scales and no normalisation at the render site. One definition,
 * shaped exactly like the contract, so demo and live data render identically.
 *
 * Everything here is deterministic. Nothing calls `Math.random()`: a demo that
 * renders differently on each request cannot be asserted against.
 */

import {
  PERSONA_NAMES,
  type AuditEvent,
  type AuditPayload,
  type FactRecord,
  type GrowthSeries,
  type MemoryPayload,
  type MetricsPayload,
  type ObservationRecord,
  type PersonaSummary,
  type PersonasPayload,
  type SessionSummary,
  type SessionsPayload,
  type TrendPoint,
  type WorkflowRunSummary,
  type WorkflowsPayload,
} from "./contracts.generated";
import { displayName } from "./runtime";

/** A fixed instant, so demo output is byte-stable across requests and tests. */
const EPOCH = 1_787_000_000;
const DAY = 86_400;

const MODELS: Record<string, [string, string]> = {
  sakking: ["huggingface", "Qwen/Qwen3-Coder-30B-A3B-Instruct"],
  sakthai: ["huggingface", "deepseek-ai/DeepSeek-V4.1-Flash"],
  saksee: ["huggingface", "deepseek-ai/DeepSeek-V4.1-Flash"],
  saksit: ["huggingface", "deepseek-ai/DeepSeek-V4-Flash"],
  sakjules: ["huggingface", "deepseek-ai/DeepSeek-V4.1-Flash"],
  saktan: ["ollama", "sakthai"],
};

/** Per-persona demo run counts. Deliberately uneven, and one persona idle. */
const RUNS: Record<string, number> = {
  sakking: 82,
  sakthai: 214,
  saksee: 137,
  saksit: 46,
  sakjules: 91,
  saktan: 0,
};

function isoDay(offsetDays: number): string {
  return new Date((EPOCH + offsetDays * DAY) * 1000).toISOString().slice(0, 10);
}

export function demoPersonas(): PersonasPayload {
  const personas: PersonaSummary[] = PERSONA_NAMES.map((name, index) => {
    const runs = RUNS[name] ?? 0;
    const [provider, model] = MODELS[name] ?? ["huggingface", "unknown"];
    return {
      name,
      display_name: displayName(name),
      provider,
      model,
      // SakTan has never run in this sample: an idle persona is a real state,
      // and the UI must render it rather than hide it.
      has_shard: runs > 0,
      fact_count: runs * 3,
      observation_count: Math.floor(runs / 4),
      runs,
      errors: Math.floor(runs / 25),
      avg_latency_ms: 320 + index * 45,
      input_tokens: runs * 820,
      output_tokens: runs * 310,
      last_run_at: runs > 0 ? EPOCH - index * 900 : null,
      charge: null,
      current_stage: null,
    };
  });
  return { personas, unattributed_runs: 37 };
}

export function demoMetrics(query?: { personas?: string[] | null }): MetricsPayload {
  // Under a persona filter the sample aggregates are scaled by that persona's
  // share of the family's runs, taken from `demoPersonas` — so the filtered KPI
  // strip agrees with the cards on the overview instead of contradicting them.
  const wanted = query?.personas;
  const share = (() => {
    if (!wanted || wanted.length === 0) return 1;
    const familyRuns = PERSONA_NAMES.reduce((sum, name) => sum + (RUNS[name] ?? 0), 0);
    if (familyRuns === 0) return 0;
    return wanted.reduce((sum, name) => sum + (RUNS[name] ?? 0), 0) / familyRuns;
  })();
  const scale = (value: number) => Math.round(value * share);

  const trends: TrendPoint[] = Array.from({ length: 14 }, (_, i) => ({
    date: isoDay(i - 13),
    runs: scale(28 + ((i * 7) % 23)),
    errors: scale(i % 5 === 0 ? 2 : 1),
    // A mean is not a total: latency does not scale with how many personas
    // are selected.
    avg_latency_ms: 300 + ((i * 31) % 180),
    input_tokens: scale(12_000 + i * 640),
    output_tokens: scale(4_100 + i * 210),
  }));
  const total = trends.reduce((sum, t) => sum + t.runs, 0);
  const inputTokens = trends.reduce((sum, t) => sum + t.input_tokens, 0);
  const outputTokens = trends.reduce((sum, t) => sum + t.output_tokens, 0);

  const maxTokens = scale(29);
  const toolUse = scale(12);
  const stopReasons = {
    end_turn: Math.max(0, total - maxTokens - toolUse),
    max_tokens: maxTokens,
    tool_use: toolUse,
  };

  return {
    total_runs: total,
    error_rate: 0.021,
    avg_latency_ms: 388,
    tokens: {
      input_tokens: inputTokens,
      output_tokens: outputTokens,
      total_tokens: inputTokens + outputTokens,
    },
    // A partition of `total`, not three independently scaled figures: taking
    // `end_turn` as the remainder makes the histogram sum to the run count
    // above it exactly, where rounding each share separately drifts by one.
    // Clamped, since a small enough share leaves no remainder to give.
    stop_reasons: stopReasons,
    per_model: {
      "deepseek-ai/DeepSeek-V4.1-Flash": {
        count: scale(351),
        input_tokens: scale(288_000),
        output_tokens: scale(109_000),
        avg_latency_s: 0.34,
      },
      "Qwen/Qwen3-Coder-30B-A3B-Instruct": {
        count: scale(82),
        input_tokens: scale(67_000),
        output_tokens: scale(25_000),
        avg_latency_s: 0.62,
      },
      "deepseek-ai/DeepSeek-V4-Flash": {
        count: scale(46),
        input_tokens: scale(37_000),
        output_tokens: scale(14_000),
        avg_latency_s: 0.48,
      },
    },
    trends,
  };
}

const DEMO_TASKS = [
  "Summarise this week's session logs",
  "Draft the release notes for v2.1",
  "Audit the guardrail bypass regression tests",
  "Reconcile the persona skill counts on disk",
  "Check the HF dataset card metadata",
  "Consolidate duplicate memory facts",
  "Review the nightly eval trend",
  "Prepare the ServiceQuoteBot revenue rollup",
];

export function demoSessions(query?: {
  search?: string | null;
  limit?: number;
  offset?: number;
  personas?: string[] | null;
}) {
  const all: SessionSummary[] = DEMO_TASKS.map((task, i) => {
    const persona = i % 4 === 3 ? null : PERSONA_NAMES[i % PERSONA_NAMES.length];
    return {
      id: `${EPOCH - i * 1800}_demo${i.toString().padStart(4, "0")}`,
      timestamp: EPOCH - i * 1800,
      // Every fourth session is unattributed, mirroring a real log that
      // predates persona attribution.
      persona,
      task,
      model: persona ? (MODELS[persona]?.[1] ?? "unknown") : "claude-opus-4-8",
      iterations: 1 + (i % 4),
      stop_reason: i % 7 === 6 ? "max_tokens" : "end_turn",
      tokens: {
        input_tokens: 900 + i * 120,
        output_tokens: 300 + i * 40,
        total_tokens: 1200 + i * 160,
      },
      message_count: 2 + (i % 6),
      tool_call_count: i % 3,
      had_error: i % 8 === 7,
    };
  });

  // Persona first, then search, matching the order the real sources apply
  // them — so the count below describes the same set that is paged.
  const wanted = query?.personas;
  const scoped =
    wanted && wanted.length > 0
      ? all.filter((s) => s.persona !== null && wanted.includes(s.persona))
      : all;

  const search = query?.search?.trim().toLowerCase();
  const filtered = search
    ? scoped.filter((s) => `${s.task} ${s.model} ${s.persona}`.toLowerCase().includes(search))
    : scoped;
  const offset = Math.max(0, query?.offset ?? 0);
  const limit = Math.min(100, Math.max(1, query?.limit ?? 20));

  const payload: SessionsPayload = {
    sessions: filtered.slice(offset, offset + limit),
    total: filtered.length,
    detail: null,
  };
  return payload;
}

function growth(start: number, step: number): GrowthSeries {
  const labels: string[] = [];
  const values: number[] = [];
  let running = start;
  for (let i = 0; i < 30; i += 1) {
    running += step + (i % 4);
    labels.push(isoDay(i - 29));
    values.push(running);
  }
  return { labels, values };
}

export function demoMemory(query?: {
  query?: string | null;
  limit?: number;
  personas?: string[] | null;
}): MemoryPayload {
  const facts: FactRecord[] = [
    ["preference", "theme", "Prefers a dark, low-contrast terminal"],
    ["profile", "location", "Based in Cork, Ireland"],
    ["note", null, "Nightly consolidation runs at 03:00 UTC"],
    ["preference", "tone", "Wants answers direct, without preamble"],
    ["note", null, "SakKing owns the coding-heavy workloads"],
    ["profile", "budget", "Every operation must stay zero-cost"],
  ].map(([kind, key, value], i) => ({
    id: i + 1,
    persona: PERSONA_NAMES[i % PERSONA_NAMES.length],
    kind: kind as string,
    key: key as string | null,
    value: value as string,
    tags: i % 2 === 0 ? ["core"] : [],
    created_at: EPOCH - i * 7200,
    updated_at: EPOCH - i * 3600,
  }));

  const observations: ObservationRecord[] = [
    "Works late into the evening most days",
    "Prefers plans reviewed before any code lands",
    "Reads test output closely and expects it quoted",
    "Treats stale documentation as a real defect",
  ].map((summary, i) => ({
    id: i + 1,
    persona: PERSONA_NAMES[i % PERSONA_NAMES.length],
    summary,
    weight: 2.5 - i * 0.3,
    confidence: 0.92 - i * 0.07,
    created_at: EPOCH - i * 10_800,
  }));

  const wanted = query?.personas;
  const scopedFacts =
    wanted && wanted.length > 0 ? facts.filter((f) => wanted.includes(f.persona)) : facts;
  const scopedObservations =
    wanted && wanted.length > 0
      ? observations.filter((o) => wanted.includes(o.persona))
      : observations;

  // The demo totals are deliberately larger than the row list: they stand in
  // for a store the sample rows are a window onto. Under a persona filter they
  // are scaled by the fraction of the family selected, so the headline figure
  // moves with the filter instead of contradicting the rows beneath it.
  const share = wanted && wanted.length > 0 ? wanted.length / PERSONA_NAMES.length : 1;
  const scale = (value: number) => Math.round(value * share);

  const search = query?.query?.trim().toLowerCase();
  const limit = Math.min(500, Math.max(1, query?.limit ?? 100));

  return {
    facts: (search
      ? scopedFacts.filter((f) => `${f.kind} ${f.key} ${f.value}`.toLowerCase().includes(search))
      : scopedFacts
    ).slice(0, limit),
    observations: (search
      ? scopedObservations.filter((o) => o.summary.toLowerCase().includes(search))
      : scopedObservations
    ).slice(0, limit),
    total_facts: scale(412),
    total_observations: scale(87),
    facts_this_week: scale(23),
    observations_this_week: scale(6),
    // A fractional step would put non-integer fact counts on the axis.
    fact_growth: growth(scale(280), Math.max(1, Math.round(4 * share))),
    observation_growth: growth(scale(52), 1),
    kind_counts: {
      note: scale(198),
      preference: scale(96),
      profile: scale(71),
      lead: scale(31),
      revenue: scale(16),
    },
  };
}

export function demoAudit(query?: {
  severity?: string | null;
  limit?: number;
  personas?: string[] | null;
}): AuditPayload {
  // Each sample event is seeded under one persona's root, mirroring the real
  // source: an AuditEvent carries no persona, so attribution is positional —
  // only that persona's process writes to that root.
  const seeded = [
    ["mcp_validation", "high", "Rejected an MCP server outside the allowlist"],
    ["symlink_detected", "medium", "Symlink encountered while resolving a read path"],
    ["env_pin", "low", "Environment fingerprint verified at startup"],
    ["shell_hardening", "critical", "Blocked a destructive shell command"],
    ["config_integrity", "low", "Config file checksum unchanged"],
    ["path_validation", "medium", "Denied a read outside the allowed roots"],
  ].map(([type, severity, message], i) => ({
    root: PERSONA_NAMES[i % PERSONA_NAMES.length],
    event: {
      timestamp: EPOCH - i * 5400,
      type: type as string,
      severity: severity as string,
      message: message as string,
      details: { source: "demo" },
    },
  }));

  const wantedPersonas = query?.personas;
  const events: AuditEvent[] = (
    wantedPersonas && wantedPersonas.length > 0
      ? seeded.filter((entry) => wantedPersonas.includes(entry.root))
      : seeded
  ).map((entry) => entry.event);

  const counts: Record<string, number> = {};
  for (const event of events) {
    counts[event.severity] = (counts[event.severity] ?? 0) + 1;
  }

  const wanted = query?.severity?.trim().toLowerCase();
  // An unknown severity narrows to nothing — it must not fall back to
  // returning everything, which is what the old reader did.
  const filtered = wanted ? events.filter((e) => e.severity.toLowerCase() === wanted) : events;
  const limit = Math.min(1000, Math.max(1, query?.limit ?? 200));

  return {
    events: filtered.slice(0, limit),
    severity_counts: counts,
    total: filtered.length,
  };
}

const demoWorkflowStatusOverrides = new Map<string, string>();
const demoArchivedWorkflowIds = new Set<string>();
const demoDeletedWorkflowIds = new Set<string>();

export function mutateDemoWorkflows(
  action: "update_status" | "archive" | "delete",
  runIds: string[],
  status?: string,
): { updated: string[]; archived: string[]; deleted: string[]; missing: string[] } {
  const knownIds = new Set(
    ["demo-run-1", "demo-run-2", "demo-run-3", "demo-run-4"].filter(
      (id) => !demoArchivedWorkflowIds.has(id) && !demoDeletedWorkflowIds.has(id),
    ),
  );
  const updated: string[] = [];
  const archived: string[] = [];
  const deleted: string[] = [];
  const missing: string[] = [];

  for (const id of runIds) {
    if (!knownIds.has(id)) {
      missing.push(id);
      continue;
    }
    if (action === "archive") {
      demoArchivedWorkflowIds.add(id);
      demoWorkflowStatusOverrides.delete(id);
      archived.push(id);
    } else if (action === "delete") {
      demoDeletedWorkflowIds.add(id);
      demoArchivedWorkflowIds.delete(id);
      demoWorkflowStatusOverrides.delete(id);
      deleted.push(id);
    } else if (action === "update_status" && status) {
      demoWorkflowStatusOverrides.set(id, status);
      updated.push(id);
    }
  }

  return { updated, archived, deleted, missing };
}

export function resetDemoWorkflows(): void {
  demoWorkflowStatusOverrides.clear();
  demoArchivedWorkflowIds.clear();
  demoDeletedWorkflowIds.clear();
}

export function demoWorkflows(limit = 100): WorkflowsPayload {
  const runs: WorkflowRunSummary[] = [
    ["nightly-consolidation", "completed", 6, 0],
    ["hf-card-refresh", "completed", 4, 0],
    ["eval-sweep", "failed", 5, 1],
    ["persona-skill-audit", "running", 3, 0],
  ]
    .map(([name, baseStatus, steps, failed], i) => {
      const runId = `demo-run-${i + 1}`;
      const status = demoWorkflowStatusOverrides.get(runId) ?? (baseStatus as string);
      const started = new Date((EPOCH - i * 21_600) * 1000).toISOString();
      const running = status === "running";
      return {
        run_id: runId,
        workflow_name: name as string,
        status,
        started_at: started,
        finished_at: running ? null : new Date((EPOCH - i * 21_600 + 95) * 1000).toISOString(),
        duration_seconds: running ? null : 95,
        step_count: steps as number,
        failed_steps: failed as number,
      };
    })
    .filter(
      (run) => !demoArchivedWorkflowIds.has(run.run_id) && !demoDeletedWorkflowIds.has(run.run_id),
    );
  return { runs: runs.slice(0, Math.min(500, Math.max(1, limit))) };
}
