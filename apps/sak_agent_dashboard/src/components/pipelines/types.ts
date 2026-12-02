export type PersonaId = "sakthai" | "sakking" | "saksee" | "sakjules" | "saksit" | "saktan";

export interface PipelineStepMeta {
  index: number;
  name: string;
  persona: string;
  prompt_template?: string;
  with_skills?: string[];
  output_key: string;
  max_iterations?: number;
  model?: string | null;
  provider?: string | null;
  parallel_group?: string | null;
  depends_on?: string[];
  continue_on_error?: boolean;
}

export interface PipelineDefinitionMeta {
  name: string;
  description: string;
  version?: string;
  source?: "builtin" | "custom";
  fail_fast?: boolean;
  steps_count: number;
  stages?: string[][];
  resolved_dependencies?: Record<string, string[]>;
  steps: PipelineStepMeta[];
}

export type StepStatus = "idle" | "cached" | "running" | "completed" | "failed" | "skipped";

export interface StepExecutionState {
  index: number;
  name: string;
  persona: string;
  output_key?: string;
  parallel_group?: string | null;
  depends_on?: string[];
  status: StepStatus;
  output: string;
  tokens: string[];
  tokenCount?: number;
  duration_ms?: number;
  error?: string;
  skipReason?: string;
}

export interface TeamRunSummary {
  run_id: string;
  pipeline_name: string;
  task: string;
  dry_run: boolean;
  resumed_from?: string | null;
  status: string;
  started_at: string;
  updated_at: string;
  total_duration_ms: number;
  total_tokens: number;
  steps_total: number;
  steps_completed: number;
  steps_failed: number;
}

export interface TeamRunDetail {
  run_id: string;
  pipeline_name: string;
  task: string;
  dry_run: boolean;
  resumed_from?: string | null;
  status: string;
  started_at: string;
  updated_at: string;
  total_duration_ms: number;
  total_tokens: number;
  context: Record<string, string>;
  steps: Array<{
    index?: number;
    name?: string;
    step?: string;
    persona: string;
    output_key?: string;
    status: string;
    duration_ms?: number;
    tokens?: number;
    output?: string;
    error?: string;
  }>;
  pipeline_snapshot?: PipelineDefinitionMeta;
}

export interface PipelineValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
  stages: string[][];
  resolved_dependencies: Record<string, string[]>;
}

/**
 * Canonical 5 built-in pipelines mirrored verbatim from
 * `personas/sakthai/team/builtin_pipelines.py`.
 */
export const CANONICAL_BUILTIN_PIPELINES: PipelineDefinitionMeta[] = [
  {
    name: "feature-delivery",
    description:
      "End-to-end feature delivery: Architect (SakThai) -> Dev (SakKing) -> Review (SakSee) -> CI/Verification (SakJules)",
    version: "1.0",
    source: "builtin",
    fail_fast: true,
    steps_count: 4,
    stages: [["plan"], ["implementation"], ["review"], ["verification"]],
    steps: [
      {
        index: 0,
        name: "plan",
        persona: "sakthai",
        prompt_template:
          "You are SakThai, Lead Architect. Formulate an architectural specification and concrete implementation plan for the following task:\n\n{task}",
        output_key: "plan",
        max_iterations: 8,
        depends_on: [],
      },
      {
        index: 1,
        name: "implementation",
        persona: "sakking",
        prompt_template:
          "You are SakKing, Senior Developer. Implement the code changes required to fulfill this plan.\n\nTask:\n{task}\n\nArchitectural Plan:\n{plan}",
        output_key: "code",
        max_iterations: 10,
        depends_on: ["plan"],
      },
      {
        index: 2,
        name: "review",
        persona: "saksee",
        prompt_template:
          "You are SakSee, Quality & Security Reviewer. Perform a rigorous code and design review of the plan and implementation.\n\nPlan:\n{plan}\n\nImplementation Result:\n{code}",
        output_key: "review",
        max_iterations: 8,
        depends_on: ["implementation"],
      },
      {
        index: 3,
        name: "verification",
        persona: "sakjules",
        prompt_template:
          "You are SakJules, Master of Automation & CI/CD. Review the implementation and code review feedback, then formulate test & verification coverage.\n\nReview Feedback:\n{review}\n\nImplementation:\n{code}",
        output_key: "verification",
        max_iterations: 8,
        depends_on: ["review"],
      },
    ],
  },
  {
    name: "code-review",
    description:
      "Multi-agent review: Scoping (SakThai) -> In-depth Security/Quality Review (SakSee) -> CI Testing (SakJules)",
    version: "1.0",
    source: "builtin",
    fail_fast: true,
    steps_count: 3,
    stages: [["scope"], ["review"], ["verification"]],
    steps: [
      {
        index: 0,
        name: "scope",
        persona: "sakthai",
        prompt_template: "Scope review requirements and risks for:\n\n{task}",
        output_key: "scope",
        max_iterations: 6,
        depends_on: [],
      },
      {
        index: 1,
        name: "review",
        persona: "saksee",
        prompt_template:
          "Conduct deep code review and security inspection based on the scope.\n\nTask:\n{task}\n\nScope:\n{scope}",
        output_key: "review",
        max_iterations: 8,
        depends_on: ["scope"],
      },
      {
        index: 2,
        name: "verification",
        persona: "sakjules",
        prompt_template:
          "Assess verification and test coverage recommendations for:\n\n{review}",
        output_key: "verification",
        max_iterations: 6,
        depends_on: ["review"],
      },
    ],
  },
  {
    name: "research-brief",
    description:
      "Collaborative research: Framing (SakThai) -> Market/Domain Investigation (SakSit) -> Critique & Synthesis (SakSee)",
    version: "1.0",
    source: "builtin",
    fail_fast: true,
    steps_count: 3,
    stages: [["framing"], ["investigation"], ["synthesis"]],
    steps: [
      {
        index: 0,
        name: "framing",
        persona: "sakthai",
        prompt_template: "Frame key hypotheses, questions, and goals for:\n\n{task}",
        output_key: "framing",
        max_iterations: 6,
        depends_on: [],
      },
      {
        index: 1,
        name: "investigation",
        persona: "saksit",
        prompt_template:
          "Perform domain research and structured analysis addressing:\n\n{framing}",
        output_key: "research",
        max_iterations: 8,
        depends_on: ["framing"],
      },
      {
        index: 2,
        name: "synthesis",
        persona: "saksee",
        prompt_template:
          "Synthesize and critique research findings into actionable recommendations:\n\n{research}",
        output_key: "synthesis",
        max_iterations: 6,
        depends_on: ["investigation"],
      },
    ],
  },
  {
    name: "daily-sync",
    description:
      "Cross-persona observation consolidation and sync report across all family memory shards",
    version: "1.0",
    source: "builtin",
    fail_fast: true,
    steps_count: 1,
    stages: [["sync"]],
    steps: [
      {
        index: 0,
        name: "sync",
        persona: "sakthai",
        prompt_template:
          "Query family memories and synthesize high-level progress, recent observations, and outstanding blockers across all personas. Goal: {task}",
        output_key: "sync_report",
        max_iterations: 8,
        depends_on: [],
      },
    ],
  },
  {
    name: "parallel-deep-dive",
    description:
      "Concurrent deep-dive: [SakSee Research || SakKing Tech Architecture] -> SakThai Synthesis -> SakTan Ops Audit",
    version: "1.0",
    source: "builtin",
    fail_fast: true,
    steps_count: 4,
    stages: [["research", "architecture"], ["synthesis"], ["ops_audit"]],
    steps: [
      {
        index: 0,
        name: "research",
        persona: "saksee",
        prompt_template:
          "You are SakSee. Conduct deep background research, user needs analysis, and domain references for:\n\n{task}",
        output_key: "research_findings",
        max_iterations: 8,
        parallel_group: "discovery",
        depends_on: [],
      },
      {
        index: 1,
        name: "architecture",
        persona: "sakking",
        prompt_template:
          "You are SakKing. Design technical architecture, component breakdown, and data structures for:\n\n{task}",
        output_key: "tech_design",
        max_iterations: 8,
        parallel_group: "discovery",
        depends_on: [],
      },
      {
        index: 2,
        name: "synthesis",
        persona: "sakthai",
        prompt_template:
          "You are SakThai. Synthesize parallel research and technical architecture into a cohesive implementation roadmap.\n\nTask:\n{task}\n\nResearch Findings (SakSee):\n{research_findings}\n\nTechnical Architecture (SakKing):\n{tech_design}",
        output_key: "roadmap",
        max_iterations: 8,
        depends_on: ["research", "architecture"],
      },
      {
        index: 3,
        name: "ops_audit",
        persona: "saktan",
        prompt_template:
          "You are SakTan. Audit operational readiness, deployment risks, and verification gates for the synthesized roadmap:\n\n{roadmap}",
        output_key: "ops_signoff",
        max_iterations: 6,
        depends_on: ["synthesis"],
      },
    ],
  },
];
