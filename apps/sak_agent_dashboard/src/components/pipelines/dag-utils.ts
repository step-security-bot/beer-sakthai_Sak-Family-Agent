import {
  CANONICAL_BUILTIN_PIPELINES,
  type PersonaId,
  type PipelineDefinitionMeta,
  type PipelineStepMeta,
  type PipelineValidationResult,
} from "./types";

export { CANONICAL_BUILTIN_PIPELINES };

export const VALID_PERSONAS: readonly PersonaId[] = [
  "sakthai",
  "sakking",
  "saksee",
  "sakjules",
  "saksit",
  "saktan",
];

export const SAFE_SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,63}$/;
export const SAFE_STEP_RE = /^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/;
export const MAX_PIPELINE_STEPS = 20;
export const MIN_ITERATIONS = 1;
export const MAX_ITERATIONS = 50;

export const BUILTIN_PIPELINE_NAMES: ReadonlySet<string> = new Set(
  CANONICAL_BUILTIN_PIPELINES.map((p) => p.name),
);

function legacyStages(steps: readonly PipelineStepMeta[]): PipelineStepMeta[][] {
  const stages: PipelineStepMeta[][] = [];
  let currentGroup: PipelineStepMeta[] = [];
  let currentGroupId: string | null = null;

  for (const step of steps) {
    const groupId = step.parallel_group ? step.parallel_group.trim() : null;
    if (groupId) {
      if (currentGroupId === groupId) {
        currentGroup.push(step);
      } else {
        if (currentGroup.length > 0) {
          stages.push(currentGroup);
        }
        currentGroup = [step];
        currentGroupId = groupId;
      }
    } else {
      if (currentGroup.length > 0) {
        stages.push(currentGroup);
        currentGroup = [];
        currentGroupId = null;
      }
      stages.push([step]);
    }
  }

  if (currentGroup.length > 0) {
    stages.push(currentGroup);
  }

  return stages;
}

/**
 * Normalize per-step dependencies, preserving legacy stage ordering when `depends_on` is empty.
 * Mirrors `personas/sakthai/team/dag.py::resolve_dependencies`.
 */
export function resolveDependencies(steps: readonly PipelineStepMeta[]): Record<string, string[]> {
  const legacy = legacyStages(steps);
  const stageOf = new Map<string, number>();
  legacy.forEach((stageSteps, stageIdx) => {
    for (const s of stageSteps) {
      stageOf.set(s.name, stageIdx);
    }
  });

  const resolved: Record<string, string[]> = {};
  for (const step of steps) {
    const explicit = Array.isArray(step.depends_on)
      ? Array.from(new Set(step.depends_on.map((d) => d.trim()).filter(Boolean)))
      : [];
    if (explicit.length > 0) {
      resolved[step.name] = explicit;
    } else {
      const stageIdx = stageOf.get(step.name) ?? 0;
      if (stageIdx === 0) {
        resolved[step.name] = [];
      } else {
        const prevStage = legacy[stageIdx - 1] ?? [];
        resolved[step.name] = prevStage.map((s) => s.name);
      }
    }
  }
  return resolved;
}

/**
 * Compute deterministic topological execution waves via Kahn's algorithm.
 * Throws Error on duplicate names, self-dependency, unknown dependency, or cycle.
 */
export function computeExecutionWaves(steps: readonly PipelineStepMeta[]): PipelineStepMeta[][] {
  if (steps.length === 0) return [];

  const stepMap = new Map<string, PipelineStepMeta>();
  const orderIndex = new Map<string, number>();
  steps.forEach((step, idx) => {
    if (stepMap.has(step.name)) {
      throw new Error(`Duplicate step name '${step.name}' in pipeline.`);
    }
    stepMap.set(step.name, step);
    orderIndex.set(step.name, idx);
  });

  const resolved = resolveDependencies(steps);
  const inDegree = new Map<string, number>();
  const dependents = new Map<string, string[]>();
  for (const step of steps) {
    inDegree.set(step.name, 0);
    dependents.set(step.name, []);
  }

  for (const step of steps) {
    const deps = resolved[step.name] ?? [];
    for (const dep of deps) {
      if (dep === step.name) {
        throw new Error(`Step '${step.name}' cannot depend on itself.`);
      }
      if (!stepMap.has(dep)) {
        throw new Error(`Step '${step.name}' depends on unknown step '${dep}'.`);
      }
      inDegree.set(step.name, (inDegree.get(step.name) ?? 0) + 1);
      const list = dependents.get(dep);
      if (list) list.push(step.name);
    }
  }

  let ready: string[] = [];
  for (const step of steps) {
    if ((inDegree.get(step.name) ?? 0) === 0) {
      ready.push(step.name);
    }
  }

  const waves: PipelineStepMeta[][] = [];
  let visited = 0;

  while (ready.length > 0) {
    ready.sort((a, b) => (orderIndex.get(a) ?? 0) - (orderIndex.get(b) ?? 0));
    const waveSteps: PipelineStepMeta[] = [];
    for (const name of ready) {
      const s = stepMap.get(name);
      if (s) waveSteps.push(s);
    }
    waves.push(waveSteps);

    const nextReady: string[] = [];
    for (const name of ready) {
      visited += 1;
      for (const child of dependents.get(name) ?? []) {
        const nextDeg = (inDegree.get(child) ?? 0) - 1;
        inDegree.set(child, nextDeg);
        if (nextDeg === 0) {
          nextReady.push(child);
        }
      }
    }
    ready = nextReady;
  }

  if (visited !== steps.length) {
    const cyclic = Array.from(inDegree.entries())
      .filter(([, deg]) => deg > 0)
      .map(([name]) => name)
      .sort();
    throw new Error(`Circular dependency detected involving: ${cyclic.join(", ")}`);
  }

  return waves;
}

function ancestorsOf(stepName: string, resolved: Record<string, string[]>): Set<string> {
  const ancestors = new Set<string>();
  const stack = [...(resolved[stepName] ?? [])];
  while (stack.length > 0) {
    const node = stack.pop();
    if (!node || ancestors.has(node)) continue;
    ancestors.add(node);
    for (const parent of resolved[node] ?? []) {
      stack.push(parent);
    }
  }
  return ancestors;
}

function extractTemplateFields(template: string): string[] {
  const cleaned = template.replace(/\{\{/g, "").replace(/\}\}/g, "");
  const fields: string[] = [];
  const regex = /\{([^{}]+)\}/g;
  let match: RegExpExecArray | null = regex.exec(cleaned);
  while (match !== null) {
    const raw = (match[1] ?? "").split(":")[0] ?? "";
    const root = (raw.split(".")[0] ?? "").split("[")[0]?.trim() ?? "";
    if (root) fields.push(root);
    match = regex.exec(cleaned);
  }
  return Array.from(new Set(fields));
}

export function validatePipelineDraft(
  definition: PipelineDefinitionMeta,
): PipelineValidationResult {
  const errors: string[] = [];
  const warnings: string[] = [];

  if (!SAFE_SLUG_RE.test(definition.name)) {
    errors.push(
      `Invalid pipeline name '${definition.name}'. Must match ^[a-z0-9][a-z0-9_-]{0,63}$.`,
    );
  }

  if (!definition.steps || definition.steps.length === 0) {
    errors.push("Pipeline must contain at least one step.");
    return { valid: false, errors, warnings, stages: [], resolved_dependencies: {} };
  }

  if (definition.steps.length > MAX_PIPELINE_STEPS) {
    errors.push(
      `Pipeline has ${definition.steps.length} steps; maximum allowed is ${MAX_PIPELINE_STEPS}.`,
    );
  }

  const seenNames = new Set<string>();
  const validPersonaSet = new Set<string>(VALID_PERSONAS);

  for (const step of definition.steps) {
    if (!SAFE_STEP_RE.test(step.name)) {
      errors.push(
        `Invalid step name '${step.name}'. Must match ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$.`,
      );
    }
    if (seenNames.has(step.name)) {
      errors.push(`Duplicate step name '${step.name}'.`);
    }
    seenNames.add(step.name);

    const persona = (step.persona || "").trim().toLowerCase();
    if (!validPersonaSet.has(persona)) {
      errors.push(
        `Step '${step.name}': Invalid persona '${step.persona}'. Allowed: ${VALID_PERSONAS.join(", ")}.`,
      );
    }

    const maxIter = step.max_iterations ?? 8;
    if (!Number.isInteger(maxIter) || maxIter < MIN_ITERATIONS || maxIter > MAX_ITERATIONS) {
      errors.push(
        `Step '${step.name}': max_iterations must be between ${MIN_ITERATIONS} and ${MAX_ITERATIONS}.`,
      );
    }

    if (!step.prompt_template || !step.prompt_template.trim()) {
      errors.push(`Step '${step.name}': prompt_template must be non-empty.`);
    }
  }

  let resolved: Record<string, string[]> = {};
  let stages: string[][] = [];

  if (errors.length === 0) {
    resolved = resolveDependencies(definition.steps);
    try {
      const waves = computeExecutionWaves(definition.steps);
      stages = waves.map((w) => w.map((s) => s.name));
    } catch (err: unknown) {
      errors.push(err instanceof Error ? err.message : String(err));
      return {
        valid: false,
        errors,
        warnings,
        stages,
        resolved_dependencies: resolved,
      };
    }

    const outputKeyByStep = new Map<string, string>();
    for (const s of definition.steps) {
      if (s.output_key) outputKeyByStep.set(s.name, s.output_key);
    }

    for (const step of definition.steps) {
      const fields = extractTemplateFields(step.prompt_template ?? "");
      const ancestors = ancestorsOf(step.name, resolved);
      const available = new Set<string>(["task"]);
      for (const anc of ancestors) {
        const key = outputKeyByStep.get(anc);
        if (key) available.add(key);
      }

      for (const fieldName of fields) {
        if (!available.has(fieldName)) {
          warnings.push(
            `Step '${step.name}': Placeholder '{${fieldName}}' is not produced by any upstream dependency (available: ${Array.from(available).sort().join(", ")}).`,
          );
        }
      }
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    warnings,
    stages,
    resolved_dependencies: resolved,
  };
}

function yamlScalar(value: string): string {
  if (/^[a-zA-Z0-9_.-]+$/.test(value)) {
    return value;
  }
  return JSON.stringify(value);
}

/**
 * Serialize a pipeline definition to deterministic YAML without external dependencies.
 */
export function exportPipelineYaml(defn: PipelineDefinitionMeta): string {
  const lines: string[] = [
    `name: ${yamlScalar(defn.name)}`,
    `description: ${yamlScalar(defn.description || "")}`,
    `version: ${yamlScalar(defn.version || "1.0")}`,
    `fail_fast: ${defn.fail_fast === false ? "false" : "true"}`,
    "steps:",
  ];

  for (const step of defn.steps) {
    lines.push(`  - name: ${yamlScalar(step.name)}`);
    lines.push(`    persona: ${yamlScalar(step.persona)}`);
    lines.push(`    output_key: ${yamlScalar(step.output_key || step.name)}`);
    lines.push(`    prompt_template: ${JSON.stringify(step.prompt_template || "{task}")}`);
    if (step.max_iterations !== undefined) {
      lines.push(`    max_iterations: ${step.max_iterations}`);
    }
    if (step.parallel_group) {
      lines.push(`    parallel_group: ${yamlScalar(step.parallel_group)}`);
    }
    if (step.continue_on_error) {
      lines.push("    continue_on_error: true");
    }
    if (step.depends_on && step.depends_on.length > 0) {
      lines.push(`    depends_on: [${step.depends_on.map(yamlScalar).join(", ")}]`);
    }
  }

  return `${lines.join("\n")}\n`;
}

function parseYamlValue(raw: string): unknown {
  const trimmed = raw.trim();
  if (trimmed === "true") return true;
  if (trimmed === "false") return false;
  if (trimmed === "null" || trimmed === "~") return null;
  if (/^-?\d+$/.test(trimmed)) return Number.parseInt(trimmed, 10);
  if (trimmed.startsWith("[") && trimmed.endsWith("]")) {
    const inner = trimmed.slice(1, -1).trim();
    if (!inner) return [];
    return inner.split(",").map((item) => {
      const part = item.trim();
      if (
        (part.startsWith('"') && part.endsWith('"')) ||
        (part.startsWith("'") && part.endsWith("'"))
      ) {
        try {
          return part.startsWith('"') ? JSON.parse(part) : part.slice(1, -1);
        } catch {
          return part.slice(1, -1);
        }
      }
      return part;
    });
  }
  if (trimmed.startsWith('"') && trimmed.endsWith('"')) {
    try {
      return JSON.parse(trimmed);
    } catch {
      return trimmed.slice(1, -1);
    }
  }
  if (trimmed.startsWith("'") && trimmed.endsWith("'")) {
    return trimmed.slice(1, -1);
  }
  return trimmed;
}

function normalizeImportedDefinition(raw: Record<string, unknown>): PipelineDefinitionMeta {
  const rawSteps = Array.isArray(raw.steps) ? raw.steps : [];
  const steps: PipelineStepMeta[] = rawSteps.map((entry, idx) => {
    const item = (entry && typeof entry === "object" ? entry : {}) as Record<string, unknown>;
    const name = typeof item.name === "string" ? item.name.trim() : `step_${idx + 1}`;
    const dependsOn = Array.isArray(item.depends_on)
      ? item.depends_on.map((d) => String(d).trim()).filter(Boolean)
      : undefined;
    return {
      index: idx,
      name,
      persona: typeof item.persona === "string" ? item.persona.trim().toLowerCase() : "sakthai",
      prompt_template:
        typeof item.prompt_template === "string" ? item.prompt_template : "{task}",
      output_key:
        typeof item.output_key === "string" && item.output_key.trim()
          ? item.output_key.trim()
          : name,
      max_iterations:
        typeof item.max_iterations === "number" && Number.isFinite(item.max_iterations)
          ? Math.floor(item.max_iterations)
          : 8,
      parallel_group:
        typeof item.parallel_group === "string" && item.parallel_group.trim()
          ? item.parallel_group.trim()
          : null,
      depends_on: dependsOn,
      continue_on_error: Boolean(item.continue_on_error),
    };
  });

  return {
    name: typeof raw.name === "string" ? raw.name.trim() : "custom-pipeline",
    description: typeof raw.description === "string" ? raw.description : "",
    version: typeof raw.version === "string" ? raw.version : "1.0",
    source: "custom",
    fail_fast: raw.fail_fast !== false,
    steps_count: steps.length,
    steps,
  };
}

/**
 * Parse a JSON or lightweight YAML pipeline definition string.
 */
export function parsePipelineImport(rawText: string): PipelineDefinitionMeta {
  const trimmed = rawText.trim();
  if (!trimmed) {
    throw new Error("Pipeline import text is empty.");
  }

  if (trimmed.startsWith("{")) {
    const parsed = JSON.parse(trimmed) as unknown;
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw new Error("Pipeline JSON must be an object.");
    }
    return normalizeImportedDefinition(parsed as Record<string, unknown>);
  }

  // Lightweight YAML parser supporting top-level keys and `steps:` item mappings
  const root: Record<string, unknown> = {};
  const steps: Record<string, unknown>[] = [];
  let inSteps = false;
  let currentStep: Record<string, unknown> | null = null;
  let activeListKey: string | null = null;

  for (const rawLine of trimmed.split(/\r?\n/)) {
    const line = rawLine.replace(/\t/g, "  ");
    const stripped = line.trim();
    if (!stripped || stripped.startsWith("#")) continue;

    const indent = line.length - line.trimStart().length;
    if (indent === 0) {
      activeListKey = null;
      const colonIdx = stripped.indexOf(":");
      if (colonIdx === -1) continue;
      const key = stripped.slice(0, colonIdx).trim();
      const val = stripped.slice(colonIdx + 1).trim();
      if (key === "steps") {
        inSteps = true;
        currentStep = null;
      } else {
        inSteps = false;
        root[key] = parseYamlValue(val);
      }
      continue;
    }

    if (!inSteps) continue;

    if (stripped.startsWith("- ") && indent <= 4) {
      activeListKey = null;
      currentStep = {};
      steps.push(currentStep);
      const rest = stripped.slice(2).trim();
      const colonIdx = rest.indexOf(":");
      if (colonIdx !== -1) {
        const key = rest.slice(0, colonIdx).trim();
        const val = rest.slice(colonIdx + 1).trim();
        currentStep[key] = parseYamlValue(val);
      }
      continue;
    }

    if (currentStep && stripped.startsWith("- ") && activeListKey) {
      const arr = Array.isArray(currentStep[activeListKey])
        ? (currentStep[activeListKey] as unknown[])
        : [];
      arr.push(parseYamlValue(stripped.slice(2)));
      currentStep[activeListKey] = arr;
      continue;
    }

    if (currentStep) {
      const colonIdx = stripped.indexOf(":");
      if (colonIdx !== -1) {
        const key = stripped.slice(0, colonIdx).trim();
        const val = stripped.slice(colonIdx + 1).trim();
        if (val === "") {
          currentStep[key] = [];
          activeListKey = key;
        } else {
          activeListKey = null;
          currentStep[key] = parseYamlValue(val);
        }
      }
    }
  }

  root.steps = steps;
  return normalizeImportedDefinition(root);
}
