/**
 * Component rendering against contract-shaped data.
 *
 * Every fixture here comes from `lib/demo.ts` — the one demo dataset — so a
 * component that renders in a test renders the same shapes it gets at runtime.
 * Imports are direct: a broken component fails the suite rather than falling
 * through to an inline literal.
 */

import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import ErrorBoundary from "@/app/error";
import GlobalError from "@/app/global-error";
import AgentCard from "@/components/AgentCard";
import CommandPalette from "@/components/CommandPalette";
import AgentOverview from "@/components/AgentOverview";
import AnalyticsCharts from "@/components/AnalyticsCharts";
import AuditLogs from "@/components/AuditLogs";
import DemoModeToggle from "@/components/DemoModeToggle";
import DisplayMenu from "@/components/DisplayMenu";
import { HostedNotice } from "@/components/HostedNotice";
import MemoryExplorer from "@/components/MemoryExplorer";
import PersonaFilter from "@/components/PersonaFilter";
import SessionExplorer from "@/components/SessionExplorer";
import StitchStudio from "@/components/StitchStudio";
import ToastStack, { useToasts } from "@/components/Toasts";
import WorkflowRuns from "@/components/WorkflowRuns";
import type { PersonaSummary } from "@/lib/contracts.generated";
import {
  demoAudit,
  demoMemory,
  demoMetrics,
  demoPersonas,
  demoSessions,
  demoWorkflows,
} from "@/lib/demo";
import { NAV_ITEMS } from "@/lib/nav";
import { TREND_WINDOWS, trendWindowLabel } from "@/lib/url-state";

const personas = demoPersonas();
const active = personas.personas.find((p) => p.runs > 0)!;
const idle = personas.personas.find((p) => p.runs === 0)!;

describe("AgentCard", () => {
  it("renders the persona's display name", () => {
    render(<AgentCard agent={active} />);
    expect(screen.getByText(active.display_name)).toBeInTheDocument();
  });

  it("shows a computed success rate, not a hardcoded score", () => {
    const agent: PersonaSummary = { ...active, runs: 10, errors: 2 };
    render(<AgentCard agent={agent} />);
    expect(screen.getByText("80.0%")).toBeInTheDocument();
  });

  it("says so when a persona has no runs instead of inventing a score", () => {
    render(<AgentCard agent={idle} />);
    expect(screen.getByText("no runs yet")).toBeInTheDocument();
  });

  it("labels a persona with no shard as Idle and provides status title tooltip and aria-label", () => {
    render(<AgentCard agent={idle} />);
    const badge = screen.getByLabelText("Status: Idle");
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveAttribute(
      "title",
      `${idle.display_name} has no recorded runs or memory shard`,
    );
  });

  it("reports a missing memory shard plainly", () => {
    render(<AgentCard agent={idle} />);
    expect(screen.getByText("no memory shard yet")).toBeInTheDocument();
  });

  it("renders identically across repeated renders", () => {
    // The previous card filled a missing score with Math.random().
    const first = render(<AgentCard agent={active} />).container.innerHTML;
    const second = render(<AgentCard agent={active} />).container.innerHTML;
    expect(first).toBe(second);
  });

  it("stays a single toggle button when there is no detail to open", () => {
    // The overlay/details split only exists once a card has two things to do.
    render(<AgentCard agent={active} onToggle={vi.fn()} selected={false} />);
    expect(
      screen.getByRole("button", { name: `Add ${active.display_name} to the persona filter` }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Open details/ })).not.toBeInTheDocument();
  });

  it("offers both the filter toggle and a details control without nesting them", () => {
    const { container } = render(
      <AgentCard agent={active} onToggle={vi.fn()} onOpenDetail={vi.fn()} selected={false} />,
    );
    expect(
      screen.getByRole("button", { name: `Add ${active.display_name} to the persona filter` }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: `Open details for ${active.display_name}` }),
    ).toBeInTheDocument();
    // A <button> inside a <button> is invalid, and browsers resolve it by
    // dropping one of the two controls.
    expect(container.querySelector("button button")).toBeNull();
  });

  it("reports the two controls separately", () => {
    const onToggle = vi.fn();
    const onOpenDetail = vi.fn();
    render(<AgentCard agent={active} onToggle={onToggle} onOpenDetail={onOpenDetail} />);

    fireEvent.click(screen.getByRole("button", { name: `Open details for ${active.display_name}` }));
    expect(onOpenDetail).toHaveBeenCalledTimes(1);
    expect(onToggle).not.toHaveBeenCalled();

    fireEvent.click(
      screen.getByRole("button", { name: `Add ${active.display_name} to the persona filter` }),
    );
    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it("marks the overlay toggle pressed for a selected persona", () => {
    render(<AgentCard agent={active} onToggle={vi.fn()} onOpenDetail={vi.fn()} selected />);
    expect(
      screen.getByRole("button", {
        name: `Remove ${active.display_name} from the persona filter`,
      }),
    ).toHaveAttribute("aria-pressed", "true");
  });

  it("shows an error count only when there are errors", () => {
    const { rerender } = render(<AgentCard agent={{ ...active, errors: 0 }} />);
    expect(screen.queryByText(/error/)).not.toBeInTheDocument();
    rerender(<AgentCard agent={{ ...active, errors: 3 }} />);
    const errorPill = screen.getByText("3 errors");
    expect(errorPill).toBeInTheDocument();
    expect(errorPill).toHaveAttribute("title", "Recorded errors: 3");
  });

  it("provides informative title tooltips on token count badges", () => {
    const agent = { ...active, input_tokens: 1200, output_tokens: 800 };
    render(<AgentCard agent={agent} />);
    const tokenBadge = screen.getByText("2,000 tokens");
    expect(tokenBadge).toBeInTheDocument();
    expect(tokenBadge).toHaveAttribute("title", "Total token usage: 2,000 tokens");
  });

  it("renders provider and model badges with title tooltips and aria-label attributes", () => {
    const agent = { ...active, provider: "anthropic", model: "claude-3-5-sonnet-20241022" };
    render(<AgentCard agent={agent} />);
    const providerBadge = screen.getByLabelText("Provider: anthropic");
    expect(providerBadge).toBeInTheDocument();
    expect(providerBadge).toHaveAttribute("title", "Model provider: anthropic");

    const modelBadge = screen.getByLabelText("Model: claude-3-5-sonnet-20241022");
    expect(modelBadge).toBeInTheDocument();
    expect(modelBadge).toHaveAttribute("title", "Configured model: claude-3-5-sonnet-20241022");
  });

  it("renders success rate progressbar with full ARIA progressbar attributes", () => {
    const agent: PersonaSummary = { ...active, runs: 10, errors: 2 };
    render(<AgentCard agent={agent} />);
    const progressbar = screen.getByRole("progressbar", {
      name: `${agent.display_name} success rate`,
    });
    expect(progressbar).toBeInTheDocument();
    expect(progressbar).toHaveAttribute("aria-valuenow", "80");
    expect(progressbar).toHaveAttribute("aria-valuemin", "0");
    expect(progressbar).toHaveAttribute("aria-valuemax", "100");
    expect(progressbar).toHaveAttribute("aria-valuetext", "80.0% success rate");
  });
});

describe("AgentOverview", () => {
  it("renders a card for all six personas with role='status', title, and aria-label tooltips on count badge", () => {
    render(<AgentOverview personas={personas} />);
    const badge = screen.getByText("6 Personas Registered");
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveAttribute("role", "status");
    expect(badge).toHaveAttribute("title", "6 total agent personas registered");
    expect(badge).toHaveAttribute("aria-label", "6 total agent personas registered");
  });

  it("updates count badge title and aria-label tooltips with role='status' when persona filtering is active", () => {
    render(<AgentOverview personas={personas} selected={["sakthai", "sakjules"]} />);
    const badge = screen.getByText("2 of 6 personas");
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveAttribute("role", "status");
    expect(badge).toHaveAttribute("title", "Showing 2 of 6 registered personas in filter");
    expect(badge).toHaveAttribute("aria-label", "Showing 2 of 6 registered personas in filter");
  });

  it("renders a card for all six personas", () => {
    render(<AgentOverview personas={personas} />);
    expect(screen.getByText("6 Personas Registered")).toBeInTheDocument();
  });

  it("surfaces unattributed runs rather than hiding them", () => {
    render(<AgentOverview personas={personas} />);
    expect(screen.getByText(`${personas.unattributed_runs} unattributed`)).toBeInTheDocument();
  });

  it("draws the activity calendar only once there is a trend series", () => {
    const { queryByTestId } = render(<AgentOverview personas={personas} />);
    expect(queryByTestId("activity-heatmap")).toBeNull();

    render(<AgentOverview personas={personas} trends={demoMetrics().trends} />);
    expect(screen.getByTestId("activity-heatmap")).toBeInTheDocument();
  });

  it("passes the persona name up when a card's details are opened", () => {
    const onOpenDetail = vi.fn();
    render(<AgentOverview personas={personas} onOpenDetail={onOpenDetail} />);
    fireEvent.click(screen.getByRole("button", { name: `Open details for ${active.display_name}` }));
    expect(onOpenDetail).toHaveBeenCalledWith(active.name);
  });

  it("omits the unattributed badge when there are none", () => {
    render(<AgentOverview personas={{ ...personas, unattributed_runs: 0 }} />);
    expect(screen.queryByText(/unattributed/)).not.toBeInTheDocument();
  });

  it("renders inline Clear filter button when persona filtering is active and calls onSelect([]) on click", () => {
    const onSelect = vi.fn();
    const { rerender } = render(
      <AgentOverview personas={personas} selected={["sakthai"]} onSelect={onSelect} />,
    );

    const clearButton = screen.getByRole("button", {
      name: "Clear persona filter and show all personas",
    });
    expect(clearButton).toBeInTheDocument();
    expect(clearButton).toHaveAttribute("type", "button");
    expect(clearButton).toHaveAttribute("title", "Clear filter");

    fireEvent.click(clearButton);
    expect(onSelect).toHaveBeenCalledWith([]);

    rerender(<AgentOverview personas={personas} selected={[]} onSelect={onSelect} />);
    expect(
      screen.queryByRole("button", { name: "Clear persona filter and show all personas" }),
    ).not.toBeInTheDocument();
  });
});

describe("AnalyticsCharts", () => {
  // The scope pill now carries the trend length as well as the persona count,
  // so it is asked for by test id rather than by its full sentence.
  function renderCharts(props: Partial<React.ComponentProps<typeof AnalyticsCharts>> = {}) {
    return render(
      <AnalyticsCharts
        metrics={demoMetrics()}
        trend={30}
        onTrendChange={vi.fn()}
        {...props}
      />,
    );
  }

  // The headline run/success/latency figures moved to the KPI strip, which is
  // on screen above these charts; see `shell.test.tsx`. What is left here is
  // how much of the family the per-persona charts actually speak for.
  it("says how many personas the per-persona charts are drawn from", () => {
    const attributed = personas.personas.filter((p) => p.runs > 0).length;
    renderCharts({ personas });
    expect(screen.getByTestId("analytics-scope")).toHaveTextContent(
      `${attributed} of ${personas.personas.length} personas have attributed runs`,
    );
  });

  it("counts nothing rather than guessing without a personas payload", () => {
    renderCharts();
    expect(screen.getByTestId("analytics-scope")).toHaveTextContent(
      "0 of 0 personas have attributed runs",
    );
  });

  it("renders without a personas payload", () => {
    expect(() => renderCharts()).not.toThrow();
  });

  it("draws only the last N days for a narrowed window", () => {
    renderCharts({ trend: 7 });
    const expected = Math.min(7, demoMetrics().trends.length);
    expect(screen.getByTestId("analytics-scope")).toHaveTextContent(`${expected} days of trend`);
  });

  it("draws every recorded day for the all-history window", () => {
    renderCharts({ trend: 0 });
    expect(screen.getByTestId("analytics-scope")).toHaveTextContent(
      `${demoMetrics().trends.length} days of trend`,
    );
  });

  it("marks the active window and reports a change upward", () => {
    const onTrendChange = vi.fn();
    renderCharts({ trend: 30, onTrendChange });
    expect(
      screen.getByRole("button", { name: "Set trend window to 30d" }),
    ).toHaveAttribute("aria-pressed", "true");
    fireEvent.click(screen.getByRole("button", { name: "Set trend window to 7d" }));
    expect(onTrendChange).toHaveBeenCalledWith(7);
  });

  it("offers every window the URL can carry", () => {
    renderCharts();
    for (const days of TREND_WINDOWS) {
      expect(
        screen.getByRole("button", { name: `Set trend window to ${trendWindowLabel(days)}` }),
      ).toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: `Set trend window to ${trendWindowLabel(days)}` }),
      ).toHaveAttribute("title", `Set trend window to ${trendWindowLabel(days)}`);
    }
  });

  it("renders data source badges with title tooltips and aria-labels", () => {
    renderCharts();
    const sourceBadges = screen.getAllByLabelText("Data source: eval.jsonl");
    expect(sourceBadges.length).toBeGreaterThan(0);
    expect(sourceBadges[0]).toHaveAttribute("title", "Data source: eval.jsonl");
  });

  it("renders empty chart state containers with role='status' and aria-label", () => {
    renderCharts({ metrics: { ...demoMetrics(), trends: [], stop_reasons: {} } });
    const emptyStatuses = screen.getAllByRole("status", { name: "No runs recorded yet" });
    expect(emptyStatuses.length).toBeGreaterThan(0);
  });
});

describe("MemoryExplorer", () => {
  // Two tablists can share a page, so the role alone does not identify this
  // one to a screen reader.
  it("names its tablist for assistive tech", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    expect(screen.getByRole("tablist", { name: "Memory Explorer tabs" })).toBeInTheDocument();
  });

  it("applies offset focus ring styles on tabs for keyboard accessibility", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const factsTab = screen.getByRole("tab", { name: /Facts/ });
    expect(factsTab.className).toContain("focus-visible:ring-offset-2");
    expect(factsTab.className).toContain("focus-visible:ring-offset-canvas");
  });

  it("uses roving tabIndex for active and inactive tabs", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const factsTab = screen.getByRole("tab", { name: /Facts/ });
    const obsTab = screen.getByRole("tab", { name: /Observations/ });
    expect(factsTab).toHaveAttribute("tabIndex", "0");
    expect(obsTab).toHaveAttribute("tabIndex", "-1");

    fireEvent.click(obsTab);
    expect(factsTab).toHaveAttribute("tabIndex", "-1");
    expect(obsTab).toHaveAttribute("tabIndex", "0");
  });

  it("supports keyboard arrow and home/end navigation between tabs", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const tablist = screen.getByRole("tablist", { name: "Memory Explorer tabs" });
    const factsTab = screen.getByRole("tab", { name: /Facts/ });
    const obsTab = screen.getByRole("tab", { name: /Observations/ });

    fireEvent.keyDown(tablist, { key: "ArrowRight" });
    expect(obsTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(tablist, { key: "ArrowLeft" });
    expect(factsTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(tablist, { key: "End" });
    expect(obsTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(tablist, { key: "Home" });
    expect(factsTab).toHaveAttribute("aria-selected", "true");
  });

  it("shows facts by default", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    expect(screen.getByText("Prefers a dark, low-contrast terminal")).toBeInTheDocument();
  });

  it("switches to observations and links tabpanel to tab with dynamic title tooltips and explicit button types", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    expect(screen.getByRole("tabpanel", { name: /Facts/ })).toHaveAttribute("id", "panel-facts");

    const factsTab = screen.getByRole("tab", { name: /Facts/ });
    const obsTab = screen.getByRole("tab", { name: /Observations/ });

    expect(factsTab).toHaveAttribute("type", "button");
    expect(obsTab).toHaveAttribute("type", "button");

    expect(factsTab).toHaveAttribute("title", "Viewing recorded memory facts");
    expect(obsTab).toHaveAttribute("title", "Switch to observations view");

    expect(obsTab).toHaveAttribute("aria-controls", "panel-observations");
    fireEvent.click(obsTab);

    expect(factsTab).toHaveAttribute("title", "Switch to memory facts view");
    expect(obsTab).toHaveAttribute("title", "Viewing recorded observations");

    expect(screen.getByRole("tabpanel", { name: /Observations/ })).toHaveAttribute(
      "id",
      "panel-observations",
    );
    expect(screen.getByText("Works late into the evening most days")).toBeInTheDocument();
  });

  it("provides status roles, aria-labels, and descriptive title tooltips on summary stat badges and kind count pills", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const memoryData = demoMemory();
    const factsBadge = screen.getByText(`${memoryData.total_facts.toLocaleString()} facts`).closest("span");
    expect(factsBadge).toBeInTheDocument();
    expect(factsBadge).toHaveAttribute("role", "status");
    expect(factsBadge).toHaveAttribute(
      "aria-label",
      `Total recorded facts across shards: ${memoryData.total_facts.toLocaleString()} (${memoryData.facts_this_week} added this week)`,
    );
    expect(factsBadge).toHaveAttribute(
      "title",
      `Total recorded facts across shards: ${memoryData.total_facts.toLocaleString()} (${memoryData.facts_this_week} added this week)`,
    );

    const obsBadge = screen.getByText(`${memoryData.total_observations.toLocaleString()} observations`).closest("span");
    expect(obsBadge).toBeInTheDocument();
    expect(obsBadge).toHaveAttribute("role", "status");
    expect(obsBadge).toHaveAttribute(
      "aria-label",
      `Total recorded observations across shards: ${memoryData.total_observations.toLocaleString()}`,
    );
    expect(obsBadge).toHaveAttribute(
      "title",
      `Total recorded observations across shards: ${memoryData.total_observations.toLocaleString()}`,
    );

    const topKind = Object.entries(memoryData.kind_counts)[0];
    if (topKind) {
      const kindBadge = screen.getByTitle(`Fact count for kind "${topKind[0]}": ${topKind[1].toLocaleString()}`);
      expect(kindBadge).toBeInTheDocument();
    }
  });

  it("tags each fact with its shard and provides a title tooltip", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const firstFact = demoMemory().facts[0];
    const shardBadges = screen.getAllByTitle(`Persona shard: ${firstFact.persona}`);
    expect(shardBadges.length).toBeGreaterThan(0);
  });

  it("renders descriptive title hover tooltips on Facts and Observations table headers", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    expect(screen.getByRole("columnheader", { name: "ID" })).toHaveAttribute(
      "title",
      "Unique memory fact identifier",
    );
    expect(screen.getByRole("columnheader", { name: "Kind / Key" })).toHaveAttribute(
      "title",
      "Memory category kind and lookup key",
    );
    expect(screen.getByRole("columnheader", { name: "Value" })).toHaveAttribute(
      "title",
      "Stored fact content and associated tags",
    );
    expect(screen.getByRole("columnheader", { name: "Shard" })).toHaveAttribute(
      "title",
      "Source persona database shard",
    );
    expect(screen.getByRole("columnheader", { name: "Updated" })).toHaveAttribute(
      "title",
      "Last updated timestamp (UTC)",
    );

    const obsTab = screen.getByRole("tab", { name: /Observations/ });
    fireEvent.click(obsTab);

    expect(screen.getByRole("columnheader", { name: "ID" })).toHaveAttribute(
      "title",
      "Unique observation identifier",
    );
    expect(screen.getByRole("columnheader", { name: "Shard" })).toHaveAttribute(
      "title",
      "Source persona database shard",
    );
    expect(screen.getByRole("columnheader", { name: "Observation" })).toHaveAttribute(
      "title",
      "Synthesized behavioral observation summary",
    );
    expect(screen.getByRole("columnheader", { name: "Weight" })).toHaveAttribute(
      "title",
      "Relative observation weight (significance)",
    );
    expect(screen.getByRole("columnheader", { name: "Confidence" })).toHaveAttribute(
      "title",
      "Statistical confidence score percentage",
    );
  });

  it("renders title hover tooltips on Fact table cells", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const firstFact = demoMemory().facts[0];

    const idCell = screen.getByTitle(`Fact ID: ${firstFact.id}`);
    expect(idCell).toBeInTheDocument();

    const kindTitle = `Kind: ${firstFact.kind}${firstFact.key ? `, Key: ${firstFact.key}` : ""}`;
    const kindCell = screen.getByTitle(kindTitle);
    expect(kindCell).toBeInTheDocument();

    const valueCell = screen.getByTitle(`Fact value: ${firstFact.value}`);
    expect(valueCell).toBeInTheDocument();

    const formattedTime = new Date(firstFact.updated_at * 1000).toISOString().replace("T", " ").slice(0, 16);
    const updatedCell = screen.getByTitle(`Updated at: ${formattedTime}`);
    expect(updatedCell).toBeInTheDocument();
  });

  it("renders title hover tooltips on Observation table cells", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const obsTab = screen.getByRole("tab", { name: /Observations/ });
    fireEvent.click(obsTab);

    const firstObs = demoMemory().observations[0];

    const idCell = screen.getByTitle(`Observation ID: ${firstObs.id}`);
    expect(idCell).toBeInTheDocument();

    const summaryCell = screen.getByTitle(`Observation summary: ${firstObs.summary}`);
    expect(summaryCell).toBeInTheDocument();
  });

  it("provides title tooltips and aria-labels on observation weight and confidence cells", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const obsTab = screen.getByRole("tab", { name: /Observations/ });
    fireEvent.click(obsTab);

    const firstObs = demoMemory().observations[0];
    const weightText = firstObs.weight.toFixed(2);
    const confidenceText = `${(firstObs.confidence * 100).toFixed(0)}%`;

    const weightCell = screen.getByLabelText(`Observation weight: ${weightText}`);
    expect(weightCell).toBeInTheDocument();
    expect(weightCell).toHaveAttribute("title", `Observation weight: ${weightText}`);

    const confidenceCell = screen.getByLabelText(`Confidence score: ${confidenceText}`);
    expect(confidenceCell).toBeInTheDocument();
    expect(confidenceCell).toHaveAttribute("title", `Confidence score: ${confidenceText}`);
  });

  it("renders table cell title hover tooltips for fact ID, kind/key, value, timestamp, observation ID, and summary", () => {
    const memory = demoMemory();
    const firstFact = memory.facts[0];
    const firstObs = memory.observations[0];

    render(<MemoryExplorer memory={memory} />);

    const idCell = screen.getByTitle(`Fact ID: ${firstFact.id}`);
    expect(idCell).toBeInTheDocument();

    const kindTitle = `Kind: ${firstFact.kind}${firstFact.key ? `, Key: ${firstFact.key}` : ""}`;
    const kindCell = screen.getByTitle(kindTitle);
    expect(kindCell).toBeInTheDocument();

    const valueCell = screen.getByTitle(`Fact value: ${firstFact.value}`);
    expect(valueCell).toBeInTheDocument();

    const updatedCells = screen.getAllByTitle(/^Updated at:/);
    expect(updatedCells.length).toBeGreaterThan(0);

    const obsTab = screen.getByRole("tab", { name: /Observations/ });
    fireEvent.click(obsTab);

    const obsIdCell = screen.getByTitle(`Observation ID: ${firstObs.id}`);
    expect(obsIdCell).toBeInTheDocument();

    const obsSummaryCell = screen.getByTitle(`Observation summary: ${firstObs.summary}`);
    expect(obsSummaryCell).toBeInTheDocument();
  });

  it("renders empty state guidance and icons for facts and observations", () => {
    const empty = { ...demoMemory(), facts: [], observations: [] };
    render(<MemoryExplorer memory={empty} />);
    expect(screen.getByText("No memory facts recorded yet.")).toBeInTheDocument();
    expect(
      screen.getByText(/Facts are extracted during agent runs/i),
    ).toBeInTheDocument();

    const obsTab = screen.getByRole("tab", { name: /Observations/ });
    fireEvent.click(obsTab);
    expect(screen.getByText("No observations recorded yet.")).toBeInTheDocument();
    expect(
      screen.getByText(/Observations summarize learned behaviors/i),
    ).toBeInTheDocument();
  });

  it("sets tabIndex=0 on the active tab and tabIndex=-1 on inactive tabs", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const factsTab = screen.getByRole("tab", { name: /Facts/ });
    const obsTab = screen.getByRole("tab", { name: /Observations/ });

    expect(factsTab).toHaveAttribute("tabindex", "0");
    expect(obsTab).toHaveAttribute("tabindex", "-1");

    fireEvent.click(obsTab);

    expect(factsTab).toHaveAttribute("tabindex", "-1");
    expect(obsTab).toHaveAttribute("tabindex", "0");
  });

  it("navigates tabs using Arrow keys and Home/End keys", () => {
    render(<MemoryExplorer memory={demoMemory()} />);
    const factsTab = screen.getByRole("tab", { name: /Facts/ });
    const obsTab = screen.getByRole("tab", { name: /Observations/ });

    fireEvent.keyDown(factsTab, { key: "ArrowRight" });
    expect(obsTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(obsTab, { key: "ArrowLeft" });
    expect(factsTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(factsTab, { key: "End" });
    expect(obsTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(obsTab, { key: "Home" });
    expect(factsTab).toHaveAttribute("aria-selected", "true");
  });
});

describe("AuditLogs", () => {
  it("renders total shown count badge with role='status', aria-label, and title tooltip", () => {
    const audit = demoAudit();
    render(<AuditLogs audit={audit} severity="ALL" onSeverityChange={vi.fn()} />);
    const countBadge = screen.getByText(`${audit.total.toLocaleString()} shown`);
    expect(countBadge).toBeInTheDocument();
    expect(countBadge).toHaveAttribute("role", "status");
    expect(countBadge).toHaveAttribute(
      "aria-label",
      `${audit.total.toLocaleString()} security audit events shown`,
    );
    expect(countBadge).toHaveAttribute(
      "title",
      `Total security audit events shown: ${audit.total.toLocaleString()}`,
    );
  });

  it("renders events", () => {
    render(<AuditLogs audit={demoAudit()} severity="ALL" onSeverityChange={vi.fn()} />);
    expect(screen.getByText("Blocked a destructive shell command")).toBeInTheDocument();
  });

  it("renders severity badges with explicit title tooltips and aria-labels", () => {
    render(<AuditLogs audit={demoAudit()} severity="ALL" onSeverityChange={vi.fn()} />);
    const badge = screen.getByLabelText("Severity: high");
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveAttribute("title", "Event severity level: high");
  });

  it("wraps severity filter buttons in a group with an accessible label and explicit button type", () => {
    render(<AuditLogs audit={demoAudit()} severity="ALL" onSeverityChange={vi.fn()} />);
    expect(
      screen.getByRole("group", { name: "Filter audit log by severity" }),
    ).toBeInTheDocument();
    const buttons = screen.getAllByRole("button", { name: /severity/i });
    expect(buttons.length).toBeGreaterThan(0);
    buttons.forEach((btn) => {
      expect(btn).toHaveAttribute("type", "button");
    });
  });

  it("reports the filter upward instead of filtering locally", () => {
    const onChange = vi.fn();
    render(<AuditLogs audit={demoAudit()} severity="ALL" onSeverityChange={onChange} />);
    fireEvent.click(screen.getByRole("button", { name: /critical severity/ }));
    expect(onChange).toHaveBeenCalledWith("critical");
  });

  it("marks the active severity and provides title tooltips describing selection state and counts", () => {
    const audit = demoAudit();
    const highCount = audit.severity_counts["high"] ?? 0;
    const criticalCount = audit.severity_counts["critical"] ?? 0;

    render(<AuditLogs audit={audit} severity="high" onSeverityChange={vi.fn()} />);
    const highBtn = screen.getByRole("button", { name: new RegExp(`Showing high severity events \\(${highCount} total\\)`) });
    expect(highBtn).toHaveAttribute("aria-pressed", "true");
    expect(highBtn).toHaveAttribute("title", `Showing high severity events (${highCount} total)`);

    const criticalBtn = screen.getByRole("button", { name: new RegExp(`Filter audit log by critical severity \\(${criticalCount} total\\)`) });
    expect(criticalBtn).toHaveAttribute("aria-pressed", "false");
    expect(criticalBtn).toHaveAttribute("title", `Filter audit log by critical severity (${criticalCount} total)`);

    const allBtn = screen.getByRole("button", { name: "Filter audit log by all severities" });
    expect(allBtn).toHaveAttribute("aria-pressed", "false");
    expect(allBtn).toHaveAttribute("title", "Filter audit log by all severities");
  });

  it("explains an empty log rather than looking broken", () => {
    const empty = { events: [], severity_counts: {}, total: 0 };
    render(<AuditLogs audit={empty} severity="ALL" onSeverityChange={vi.fn()} />);
    expect(screen.getByText(/An empty audit log is a normal state/)).toBeInTheDocument();
  });

  it("offers an inline reset filter button when severity filter yields no events and calls onSeverityChange", () => {
    const onChange = vi.fn();
    const empty = { events: [], severity_counts: { critical: 0 }, total: 0 };
    render(<AuditLogs audit={empty} severity="critical" onSeverityChange={onChange} />);

    expect(screen.getByText("No critical severity events recorded.")).toBeInTheDocument();
    const resetBtn = screen.getByRole("button", { name: "Reset severity filter to show all events" });
    expect(resetBtn).toBeInTheDocument();
    expect(resetBtn).toHaveAttribute("title", "Reset severity filter to show all events");
    expect(resetBtn).toHaveAttribute("type", "button");

    fireEvent.click(resetBtn);
    expect(onChange).toHaveBeenCalledWith("ALL");
  });

  it("renders table cell title hover tooltips and empty state ShieldX visual icon", () => {
    const audit = demoAudit();
    const firstEvent = audit.events[0];
    const { container, rerender } = render(<AuditLogs audit={audit} severity="ALL" onSeverityChange={vi.fn()} />);

    const timestampCell = screen.getByText(
      new Date(firstEvent.timestamp * 1000).toISOString().replace("T", " ").slice(0, 19)
    ).closest("td");
    expect(timestampCell).toHaveAttribute("title", expect.stringContaining("Recorded at:"));

    const typeCell = screen.getByText(firstEvent.type).closest("td");
    expect(typeCell).toHaveAttribute("title", `Event type: ${firstEvent.type}`);

    const messageCell = screen.getByText(firstEvent.message).closest("td");
    expect(messageCell).toHaveAttribute("title", `Event message: ${firstEvent.message}`);

    const empty = { events: [], severity_counts: { high: 0 }, total: 0 };
    rerender(<AuditLogs audit={empty} severity="high" onSeverityChange={vi.fn()} />);

    const emptyIcon = container.querySelector("td svg");
    expect(emptyIcon).toBeInTheDocument();
    expect(emptyIcon).toHaveAttribute("aria-hidden", "true");
  });

  it("renders table header cells with descriptive title hover tooltips", () => {
    render(<AuditLogs audit={demoAudit()} severity="ALL" onSeverityChange={vi.fn()} />);

    expect(screen.getByRole("columnheader", { name: "Timestamp" })).toHaveAttribute(
      "title",
      "Event timestamp (UTC)",
    );
    expect(screen.getByRole("columnheader", { name: "Severity" })).toHaveAttribute(
      "title",
      "Security event severity level",
    );
    expect(screen.getByRole("columnheader", { name: "Type" })).toHaveAttribute(
      "title",
      "Event type classification",
    );
    expect(screen.getByRole("columnheader", { name: "Message" })).toHaveAttribute(
      "title",
      "Event message",
    );
    expect(screen.getByRole("columnheader", { name: "Details" })).toHaveAttribute(
      "title",
      "Structured event details",
    );
  });
});

describe("SessionExplorer", () => {
  const sessions = demoSessions();

  function renderExplorer(overrides = {}) {
    return render(
      <SessionExplorer
        sessions={sessions.sessions}
        total={sessions.total}
        search=""
        onSearchChange={vi.fn()}
        page={1}
        pageSize={10}
        onPageChange={vi.fn()}
        onSessionSelect={vi.fn()}
        openSessionId={null}
        detail={null}
        {...overrides}
      />,
    );
  }

  it("renders header session count badge with role='status', aria-label, and title tooltip", () => {
    renderExplorer();
    const countBadge = screen.getByText(`${sessions.total.toLocaleString()} sessions`);
    expect(countBadge).toBeInTheDocument();
    expect(countBadge).toHaveAttribute("role", "status");
    expect(countBadge).toHaveAttribute(
      "aria-label",
      `${sessions.total.toLocaleString()} sessions recorded`,
    );
    expect(countBadge).toHaveAttribute(
      "title",
      `Total recorded sessions: ${sessions.total.toLocaleString()}`,
    );
  });

  it("lists sessions", () => {
    renderExplorer();
    expect(screen.getByText("Draft the release notes for v2.1")).toBeInTheDocument();
  });

  it("labels an unattributed session as such", () => {
    renderExplorer();
    expect(screen.getAllByText("unattributed").length).toBeGreaterThan(0);
  });

  it("renders persona badges and outcome status pills with explicit title tooltips and aria-labels", () => {
    renderExplorer();
    const firstSession = sessions.sessions[0];
    if (firstSession.persona) {
      const personaBadge = screen.getAllByLabelText(`Persona: ${firstSession.persona}`)[0];
      expect(personaBadge).toBeInTheDocument();
      expect(personaBadge).toHaveAttribute("title", `Persona: ${firstSession.persona}`);
    }

    const outcomeBadge = screen.getAllByLabelText(/Outcome:/)[0];
    expect(outcomeBadge).toBeInTheDocument();
    expect(outcomeBadge).toHaveAttribute(
      "title",
      `Outcome: ${firstSession.stop_reason || "unknown"}${
        firstSession.had_error ? " (error)" : " (success)"
      }`,
    );
  });

  it("provides informative title tooltip on unattributed persona badge", () => {
    const unattributedSession = {
      ...sessions.sessions[0],
      id: "unattr-1",
      persona: null,
    };
    renderExplorer({ sessions: [unattributedSession], total: 1 });
    const badge = screen.getByLabelText("Unattributed session (no persona recorded)");
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveAttribute("title", "Unattributed session (no persona recorded)");
  });

  it("renders model table cells and drawer model badge with title hover tooltips and aria-label attributes", () => {
    const firstSession = sessions.sessions[0];
    const expectedModel = firstSession.model || "—";
    const expectedTitle = firstSession.model ? `Configured model: ${firstSession.model}` : "Model not recorded";
    const expectedAriaLabel = firstSession.model ? `Model: ${firstSession.model}` : "Model not recorded";

    renderExplorer({ openSessionId: firstSession.id });

    const modelCell = screen.getAllByLabelText(expectedAriaLabel)[0];
    expect(modelCell).toBeInTheDocument();
    expect(modelCell).toHaveAttribute("title", expectedTitle);
    expect(modelCell).toHaveTextContent(expectedModel);

    const drawerModel = screen.getAllByLabelText(expectedAriaLabel)[1];
    expect(drawerModel).toBeInTheDocument();
    expect(drawerModel).toHaveAttribute("title", expectedTitle);
    expect(drawerModel).toHaveTextContent(expectedModel);
  });

  it("sends search upward for a server-side query", () => {
    const onSearchChange = vi.fn();
    renderExplorer({ onSearchChange });
    fireEvent.change(screen.getByLabelText("Search sessions"), { target: { value: "deploy" } });
    expect(onSearchChange).toHaveBeenCalledWith("deploy");
  });

  it("requests a transcript when a row is opened and has accessible aria-label", () => {
    const onSessionSelect = vi.fn();
    renderExplorer({ onSessionSelect });
    const viewButton = screen.getByRole("button", {
      name: `View transcript for task "${sessions.sessions[0].task}"`,
    });
    expect(viewButton).toBeInTheDocument();
    expect(viewButton).toHaveAttribute("title", `View transcript for task "${sessions.sessions[0].task}"`);
    expect(viewButton).toHaveAttribute("type", "button");
    fireEvent.click(viewButton);
    expect(onSessionSelect).toHaveBeenCalledWith(sessions.sessions[0].id);
  });

  it("provides descriptive aria-labels on action buttons for screen readers", () => {
    renderExplorer();
    const firstSession = sessions.sessions[0];
    const expectedLabel = `View transcript for task "${firstSession.task}"`;
    expect(screen.getByRole("button", { name: expectedLabel })).toBeInTheDocument();
  });

  // The open transcript now lives in the URL, so the page owns it: the panel
  // renders the drawer when told to and reports a close upward rather than
  // opening and closing itself.
  it("renders no drawer when nothing is open", () => {
    renderExplorer({ openSessionId: null });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("renders the drawer for the open session id", () => {
    renderExplorer({ openSessionId: sessions.sessions[0].id });
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByTestId("session-drawer")).toBeInTheDocument();
  });

  it("renders tool call badges in session drawer with title tooltips and aria-label attributes describing outcome", () => {
    const detailWithToolCalls = {
      summary: sessions.sessions[0],
      messages: [],
      tool_calls: [
        { name: "read_file", is_error: false },
        { name: "run_bash", is_error: true },
      ],
      result_text: "Done",
    };
    renderExplorer({ openSessionId: sessions.sessions[0].id, detail: detailWithToolCalls });

    const successBadge = screen.getByLabelText("Tool call: read_file (succeeded)");
    expect(successBadge).toBeInTheDocument();
    expect(successBadge).toHaveAttribute("title", "Tool call: read_file (succeeded)");

    const errorBadge = screen.getByLabelText("Tool call: run_bash (failed)");
    expect(errorBadge).toBeInTheDocument();
    expect(errorBadge).toHaveAttribute("title", "Tool call: run_bash (failed)");
  });

  it("reports a close upward instead of closing itself", () => {
    const onSessionSelect = vi.fn();
    renderExplorer({ openSessionId: sessions.sessions[0].id, onSessionSelect });
    fireEvent.click(screen.getByRole("dialog").querySelector('button[aria-label="Close detail panel"]')!);
    expect(onSessionSelect).toHaveBeenCalledWith(null);
  });

  it("closes the drawer on Escape", () => {
    const onSessionSelect = vi.fn();
    renderExplorer({ openSessionId: sessions.sessions[0].id, onSessionSelect });
    fireEvent.keyDown(document, { key: "Escape" });
    expect(onSessionSelect).toHaveBeenCalledWith(null);
  });

  it("renders an empty state naming the search term", () => {
    renderExplorer({ sessions: [], total: 0, search: "nothing" });
    expect(screen.getByText(/No sessions match/)).toBeInTheDocument();
  });

  // Ported from main (6f6ef8d, f2b0d71): a clear-search affordance and an
  // empty-state reset. Adapted because search is server-driven here, so both
  // report upward rather than mutating local state.
  it("offers a clear-search button only once there is a query with shortcut hint tooltip", () => {
    const { rerender } = renderExplorer({ search: "" });
    expect(screen.queryByLabelText("Clear search query")).not.toBeInTheDocument();
    rerender(
      <SessionExplorer
        sessions={sessions.sessions}
        total={sessions.total}
        search="deploy"
        onSearchChange={vi.fn()}
        page={1}
        pageSize={10}
        onPageChange={vi.fn()}
        onSessionSelect={vi.fn()}
        openSessionId={null}
        detail={null}
      />,
    );
    const clearBtn = screen.getByLabelText("Clear search query");
    expect(clearBtn).toBeInTheDocument();
    expect(clearBtn).toHaveAttribute("title", "Clear search query (Esc)");
  });

  it("clears the query through the parent when the button is used", () => {
    const onSearchChange = vi.fn();
    renderExplorer({ search: "deploy", onSearchChange });
    fireEvent.click(screen.getByLabelText("Clear search query"));
    expect(onSearchChange).toHaveBeenCalledWith("");
  });

  it("clears search query and stops event propagation when Escape key is pressed in search input", () => {
    const onSearchChange = vi.fn();
    renderExplorer({ search: "deploy", onSearchChange });
    const searchInput = screen.getByLabelText("Search sessions");
    const event = new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true });
    const stopPropagationSpy = vi.spyOn(event, "stopPropagation");
    fireEvent(searchInput, event);
    expect(stopPropagationSpy).toHaveBeenCalled();
    expect(onSearchChange).toHaveBeenCalledWith("");
  });

  it("focuses search input when / shortcut key is pressed", () => {
    renderExplorer();
    const searchInput = screen.getByLabelText("Search sessions");
    expect(document.activeElement).not.toBe(searchInput);

    fireEvent.keyDown(window, { key: "/" });
    expect(document.activeElement).toBe(searchInput);
  });

  it("offers a reset action from the empty state with title tooltip", () => {
    const onSearchChange = vi.fn();
    renderExplorer({ sessions: [], total: 0, search: "nothing", onSearchChange });
    const resetButton = screen.getByRole("button", { name: /Clear search and filters/i });
    expect(resetButton).toHaveAttribute("title", "Reset search query");
    fireEvent.click(resetButton);
    expect(onSearchChange).toHaveBeenCalledWith("");
  });

  // Ported from PR #1180, rewritten against the server-driven props: the
  // original asserted on a `currentPage` state this component no longer owns.
  it("says which end of the list a disabled pagination button is at", () => {
    renderExplorer({ total: 25, page: 1 });
    const prevBtn = screen.getByLabelText("Previous page");
    const nextBtn = screen.getByLabelText("Next page");
    expect(prevBtn).toHaveAttribute("title", "First page reached");
    expect(prevBtn).toHaveAttribute("type", "button");
    expect(nextBtn).toHaveAttribute("title", "Next page");
    expect(nextBtn).toHaveAttribute("type", "button");
  });

  it("names the action on a pagination button that is still usable", () => {
    renderExplorer({ total: 25, page: 3 });
    const prevBtn = screen.getByLabelText("Previous page");
    const nextBtn = screen.getByLabelText("Next page");
    expect(prevBtn).toHaveAttribute("title", "Previous page");
    expect(prevBtn).toHaveAttribute("type", "button");
    expect(nextBtn).toHaveAttribute("title", "Last page reached");
    expect(nextBtn).toHaveAttribute("type", "button");
  });

  it("shows no reset action when the list is empty for lack of data", () => {
    renderExplorer({ sessions: [], total: 0, search: "" });
    expect(screen.getByText("No sessions recorded yet.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Clear search/i })).not.toBeInTheDocument();
  });

  it("marks active selected row with aria-selected='true' and active background class", () => {
    const selectedSession = sessions.sessions[0];
    const { container } = renderExplorer({ openSessionId: selectedSession.id });
    const selectedRow = container.querySelector(`tr[aria-selected="true"]`);
    expect(selectedRow).toBeInTheDocument();
    expect(selectedRow).toHaveClass("bg-raised/80");
  });

  it("announces session search match count updates to screen readers via polite live region", () => {
    const { rerender } = renderExplorer({ search: "deploy", sessions: [sessions.sessions[0]] });
    expect(screen.getByText("1 session found")).toBeInTheDocument();

    rerender(
      <SessionExplorer
        sessions={[]}
        total={0}
        search="nonexistent"
        onSearchChange={vi.fn()}
        page={1}
        pageSize={10}
        onPageChange={vi.fn()}
        onSessionSelect={vi.fn()}
        openSessionId={null}
        detail={null}
      />,
    );
    expect(screen.getByText("0 sessions found")).toBeInTheDocument();
  });
});

describe("WorkflowRuns", () => {
  const workflows = demoWorkflows();

  it("renders header workflow run count badge with role='status', aria-label, and title tooltip", () => {
    render(<WorkflowRuns runs={workflows.runs} onRunSelect={vi.fn()} openRunId={null} detail={null} />);
    const countBadge = screen.getByText(`${workflows.runs.length} runs`);
    expect(countBadge).toBeInTheDocument();
    expect(countBadge).toHaveAttribute("role", "status");
    expect(countBadge).toHaveAttribute(
      "aria-label",
      `${workflows.runs.length} workflow runs recorded`,
    );
    expect(countBadge).toHaveAttribute(
      "title",
      `Total workflow runs recorded: ${workflows.runs.length}`,
    );
  });

  it("lists runs with their status", () => {
    render(<WorkflowRuns runs={workflows.runs} onRunSelect={vi.fn()} openRunId={null} detail={null} />);
    expect(screen.getByText("nightly-consolidation")).toBeInTheDocument();
    expect(screen.getAllByText("completed").length).toBeGreaterThan(0);
  });

  it("renders status pills with explicit title tooltips and aria-labels", () => {
    render(<WorkflowRuns runs={workflows.runs} onRunSelect={vi.fn()} openRunId={null} detail={null} />);
    const statusPill = screen.getAllByLabelText("Status: completed")[0];
    expect(statusPill).toBeInTheDocument();
    expect(statusPill).toHaveAttribute("title", "Workflow run status: completed");
  });

  it("marks failed steps", () => {
    render(<WorkflowRuns runs={workflows.runs} onRunSelect={vi.fn()} openRunId={null} detail={null} />);
    expect(screen.getByText("(1 failed)")).toBeInTheDocument();
  });

  it("requests detail when a run is opened", () => {
    const onRunSelect = vi.fn();
    render(<WorkflowRuns runs={workflows.runs} onRunSelect={onRunSelect} openRunId={null} detail={null} />);
    const expectedLabel = `View steps for ${workflows.runs[0].workflow_name || workflows.runs[0].run_id}`;
    const stepsButton = screen.getByRole("button", { name: expectedLabel });
    expect(stepsButton).toHaveAttribute("title", expectedLabel);
    expect(stepsButton).toHaveAttribute("type", "button");
    fireEvent.click(stepsButton);
    expect(onRunSelect).toHaveBeenCalledWith(workflows.runs[0].run_id);
  });

  it("shows step detail in the drawer", () => {
    const detail = {
      summary: workflows.runs[0],
      steps: [
        {
          step_id: "fetch",
          status: "failed",
          attempts: 3,
          error: "boom",
          started_at: null,
          finished_at: null,
          duration_seconds: null,
        },
      ],
    };
    render(
      <WorkflowRuns
        runs={workflows.runs}
        onRunSelect={vi.fn()}
        openRunId={workflows.runs[0].run_id}
        detail={detail}
      />,
    );
    expect(screen.getByText("fetch")).toBeInTheDocument();
    expect(screen.getByText("boom")).toBeInTheDocument();
    expect(screen.getByText("3 attempts")).toBeInTheDocument();
  });

  it("renders step metrics with hover tooltips and step error in an accessible alert container", () => {
    const detail = {
      summary: workflows.runs[0],
      steps: [
        {
          step_id: "fetch",
          status: "failed",
          attempts: 3,
          error: "API timeout",
          started_at: null,
          finished_at: null,
          duration_seconds: 4.5,
        },
      ],
    };
    render(
      <WorkflowRuns
        runs={workflows.runs}
        onRunSelect={vi.fn()}
        openRunId={workflows.runs[0].run_id}
        detail={detail}
      />,
    );
    const durationSpan = screen.getByText("4.5s");
    expect(durationSpan).toHaveAttribute("title", "Step duration: 4.5s");

    const attemptsSpan = screen.getByText("3 attempts");
    expect(attemptsSpan).toHaveAttribute("title", "Execution attempts: 3 (3 attempts)");

    const errorAlert = screen.getByRole("alert", { name: "Step execution error" });
    expect(errorAlert).toBeInTheDocument();
    expect(errorAlert).toHaveAttribute("title", "Step error: API timeout");
    expect(errorAlert).toHaveTextContent("API timeout");
  });

  it("renders an empty state with contextual icon and message", () => {
    const { container } = render(
      <WorkflowRuns runs={[]} onRunSelect={vi.fn()} openRunId={null} detail={null} />,
    );
    expect(screen.getByText("No workflow runs recorded yet.")).toBeInTheDocument();
    const svgIcon = container.querySelector("td svg");
    expect(svgIcon).toBeInTheDocument();
    expect(svgIcon).toHaveAttribute("aria-hidden", "true");
  });

  // Workflow runs record no persona, so this panel cannot honour the global
  // filter — and must not let the topbar's filter imply that it did.
  it("says so when a persona filter it cannot honour is active", () => {
    render(
      <WorkflowRuns
        runs={workflows.runs}
        onRunSelect={vi.fn()}
        openRunId={null}
        familyWide
        detail={null}
      />,
    );
    expect(screen.getByTestId("workflows-family-wide")).toBeInTheDocument();
  });

  it("stays quiet when no filter is active", () => {
    render(
      <WorkflowRuns runs={workflows.runs} onRunSelect={vi.fn()} openRunId={null} detail={null} />,
    );
    expect(screen.queryByTestId("workflows-family-wide")).not.toBeInTheDocument();
  });

  it("marks active selected row with aria-selected='true' and active background class", () => {
    const selectedRun = workflows.runs[0];
    const { container } = render(
      <WorkflowRuns runs={workflows.runs} onRunSelect={vi.fn()} openRunId={selectedRun.run_id} detail={null} />,
    );
    const selectedRow = container.querySelector(`tr[aria-selected="true"]`);
    expect(selectedRow).toBeInTheDocument();
    expect(selectedRow).toHaveClass("bg-raised/80");
  });

  it("renders execution metric table cells with explicit title hover tooltips", () => {
    const { container } = render(
      <WorkflowRuns runs={workflows.runs} onRunSelect={vi.fn()} openRunId={null} detail={null} />,
    );
    const firstRun = workflows.runs[0];
    const startedCell = container.querySelector(`td[title^="Started:"]`);
    const durationCell = container.querySelector(`td[title^="Execution duration:"]`);
    const stepCountCell = container.querySelector(`td[title^="Step count:"]`);

    expect(startedCell).toBeInTheDocument();
    expect(startedCell).toHaveAttribute("title", expect.stringContaining("Started:"));

    expect(durationCell).toBeInTheDocument();
    expect(durationCell).toHaveAttribute("title", expect.stringContaining("Execution duration:"));

    expect(stepCountCell).toBeInTheDocument();
    expect(stepCountCell).toHaveAttribute(
      "title",
      expect.stringContaining(`Step count: ${firstRun.step_count}`),
    );
  });

  it("supports multi-selection checkboxes without opening the step drawer", () => {
    const onRunSelect = vi.fn();
    render(
      <WorkflowRuns runs={workflows.runs} onRunSelect={onRunSelect} openRunId={null} detail={null} />,
    );

    const selectAll = screen.getByRole("checkbox", {
      name: "Select all workflow runs",
    }) as HTMLInputElement;
    expect(selectAll.checked).toBe(false);
    expect(selectAll.indeterminate).toBe(false);
    expect(screen.queryByTestId("workflow-bulk-toolbar")).not.toBeInTheDocument();

    const firstCheckbox = screen.getByRole("checkbox", {
      name: `Select workflow run ${workflows.runs[0].workflow_name}`,
    });
    fireEvent.click(firstCheckbox);

    expect(onRunSelect).not.toHaveBeenCalled();
    expect(selectAll.indeterminate).toBe(true);
    expect(screen.getByTestId("workflow-bulk-toolbar")).toBeInTheDocument();
    expect(screen.getByText("1 selected")).toBeInTheDocument();

    fireEvent.click(selectAll);
    expect(selectAll.checked).toBe(true);
    expect(screen.getByText(`${workflows.runs.length} selected`)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Clear" }));
    expect(screen.queryByTestId("workflow-bulk-toolbar")).not.toBeInTheDocument();
  });

  it("invokes onBulkStatusUpdate and onBulkArchive for selected runs", async () => {
    const onBulkStatusUpdate = vi.fn().mockResolvedValue(undefined);
    const onBulkArchive = vi.fn().mockResolvedValue(undefined);

    render(
      <WorkflowRuns
        runs={workflows.runs}
        onRunSelect={vi.fn()}
        openRunId={null}
        detail={null}
        onBulkStatusUpdate={onBulkStatusUpdate}
        onBulkArchive={onBulkArchive}
      />,
    );

    fireEvent.click(
      screen.getByRole("checkbox", {
        name: `Select workflow run ${workflows.runs[0].workflow_name}`,
      }),
    );
    fireEvent.click(
      screen.getByRole("checkbox", {
        name: `Select workflow run ${workflows.runs[1].workflow_name}`,
      }),
    );

    fireEvent.change(screen.getByLabelText("Bulk status"), {
      target: { value: "failed" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Apply Status" }));

    await waitFor(() => {
      expect(onBulkStatusUpdate).toHaveBeenCalledWith(
        [workflows.runs[0].run_id, workflows.runs[1].run_id],
        "failed",
      );
    });
    await waitFor(() => {
      expect(screen.queryByTestId("workflow-bulk-toolbar")).not.toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("checkbox", { name: "Select all workflow runs" }));
    fireEvent.click(screen.getByRole("button", { name: "Archive Selected" }));

    await waitFor(() => {
      expect(onBulkArchive).toHaveBeenCalledWith(workflows.runs.map((r) => r.run_id));
    });
  });

  it("opens an 'Are you sure?' confirmation dialog for bulk delete and supports cancel/confirm", async () => {
    const onBulkDelete = vi.fn().mockResolvedValue(undefined);

    render(
      <WorkflowRuns
        runs={workflows.runs}
        onRunSelect={vi.fn()}
        openRunId={null}
        detail={null}
        onBulkDelete={onBulkDelete}
      />,
    );

    fireEvent.click(
      screen.getByRole("checkbox", {
        name: `Select workflow run ${workflows.runs[0].workflow_name}`,
      }),
    );
    fireEvent.click(
      screen.getByRole("checkbox", {
        name: `Select workflow run ${workflows.runs[1].workflow_name}`,
      }),
    );

    fireEvent.click(screen.getByRole("button", { name: "Delete Selected" }));

    const dialog = screen.getByTestId("workflow-delete-dialog");
    expect(dialog).toBeInTheDocument();
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(dialog).toHaveTextContent(/Are you sure/i);
    expect(onBulkDelete).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(screen.queryByTestId("workflow-delete-dialog")).not.toBeInTheDocument();
    expect(onBulkDelete).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Delete Selected" }));
    expect(screen.getByTestId("workflow-delete-dialog")).toBeInTheDocument();

    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByTestId("workflow-delete-dialog")).not.toBeInTheDocument();
    expect(onBulkDelete).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Delete Selected" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete Permanently" }));

    await waitFor(() => {
      expect(onBulkDelete).toHaveBeenCalledWith([
        workflows.runs[0].run_id,
        workflows.runs[1].run_id,
      ]);
    });
    await waitFor(() => {
      expect(screen.queryByTestId("workflow-delete-dialog")).not.toBeInTheDocument();
      expect(screen.queryByTestId("workflow-bulk-toolbar")).not.toBeInTheDocument();
    });
  });
});

describe("PersonaFilter", () => {
  it("includes visible label text in trigger button aria-label for WCAG 2.5.3 compliance", () => {
    const { rerender } = render(<PersonaFilter selected={[]} onChange={vi.fn()} />);
    const trigger = screen.getByTestId("persona-filter");
    expect(trigger).toHaveAttribute("aria-label", "All personas - Filter by persona");

    rerender(<PersonaFilter selected={["sakthai"]} onChange={vi.fn()} />);
    expect(trigger).toHaveAttribute("aria-label", "SakThai - Filter by persona");

    rerender(<PersonaFilter selected={["sakthai", "sakjules"]} onChange={vi.fn()} />);
    expect(trigger).toHaveAttribute("aria-label", "2 personas - Filter by persona");
  });

  it("renders dynamic title tooltips and WCAG 2.5.3 compliant aria-label on trigger based on selection state", () => {
    const { rerender } = render(<PersonaFilter selected={[]} onChange={vi.fn()} />);
    const trigger = screen.getByTestId("persona-filter");
    expect(trigger).toHaveAttribute("title", "Filter dashboard by persona");
    expect(trigger).toHaveAttribute("aria-label", "All personas - Filter by persona");

    rerender(<PersonaFilter selected={["sakthai"]} onChange={vi.fn()} />);
    expect(trigger).toHaveAttribute("title", "Filter by persona (Selected: SakThai)");
    expect(trigger).toHaveAttribute("aria-label", "SakThai - Filter by persona");
  });

  it("renders trigger and clear filter controls as separate non-nested buttons when filter is active", () => {
    const onChange = vi.fn();
    const { container } = render(<PersonaFilter selected={["sakthai"]} onChange={onChange} />);

    const triggerButton = screen.getByTestId("persona-filter");
    const clearButton = screen.getByRole("button", { name: "Clear persona filter" });

    expect(triggerButton).toBeInTheDocument();
    expect(clearButton).toBeInTheDocument();

    // Verify there are no nested <button> elements inside another <button>
    expect(container.querySelector("button button")).toBeNull();

    fireEvent.click(clearButton);
    expect(onChange).toHaveBeenCalledWith([]);
  });

  it("opens menu on trigger click, auto-focuses first item, provides menu item title tooltips, and navigates items via Arrow keys and Home/End", () => {
    const onChange = vi.fn();

    const { rerender } = render(<PersonaFilter selected={[]} onChange={onChange} />);

    const trigger = screen.getByTestId("persona-filter");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();

    fireEvent.click(trigger);
    const menu = screen.getByRole("menu", { name: "Filter by persona" });
    expect(menu).toBeInTheDocument();
    expect(menu).toHaveClass("top-full");

    const allPersonasItem = screen.getByRole("menuitem", { name: /All personas/ });
    expect(allPersonasItem).toHaveAttribute("title", "Show all personas");

    const sakthaiCheckbox = screen.getByRole("menuitemcheckbox", { name: /SakThai/ });
    expect(sakthaiCheckbox).toHaveAttribute("title", "Filter by SakThai persona");

    rerender(<PersonaFilter selected={[]} onChange={onChange} counts={{ sakthai: 12 }} />);
    expect(screen.getByRole("menuitemcheckbox", { name: /SakThai/ })).toHaveAttribute(
      "title",
      "Filter by SakThai persona (12 runs)",
    );

    const menuItems = [
      ...screen.getAllByRole("menuitem"),
      ...screen.getAllByRole("menuitemcheckbox"),
    ];
    expect(menuItems.length).toBeGreaterThan(1);
    expect(menuItems[0]).toHaveFocus();

    fireEvent.keyDown(menuItems[0], { key: "ArrowDown" });
    expect(menuItems[1]).toHaveFocus();

    fireEvent.keyDown(menuItems[1], { key: "ArrowUp" });
    expect(menuItems[0]).toHaveFocus();

    fireEvent.keyDown(menuItems[0], { key: "End" });
    expect(menuItems[menuItems.length - 1]).toHaveFocus();

    fireEvent.keyDown(menuItems[menuItems.length - 1], { key: "Home" });
    expect(menuItems[0]).toHaveFocus();
  });
});

describe("StitchStudio", () => {
  it("renders preset buttons and view tab buttons with explicit title tooltip attributes", () => {
    render(<StitchStudio />);
    const activePresetButton = screen.getByRole("button", {
      name: "SakThai Interactive Agent Drawer - active preset",
    });
    expect(activePresetButton).toHaveAttribute("title", "SakThai Interactive Agent Drawer (active preset)");

    const inactivePresetButton = screen.getByRole("button", {
      name: "Multi-Agent System Architecture - select preset",
    });
    expect(inactivePresetButton).toHaveAttribute("title", "Select Multi-Agent System Architecture");

    const previewTab = screen.getByRole("tab", { name: /Live Preview/ });
    const codeTab = screen.getByRole("tab", { name: /TSX Code/ });
    const specTab = screen.getByRole("tab", { name: /Stitch JSON Spec/ });
    const copyButton = screen.getByRole("button", { name: "Copy Code snippet" });

    expect(previewTab).toHaveAttribute("title", "Viewing Live Preview");
    expect(codeTab).toHaveAttribute("title", "Switch to TSX Code view");
    expect(specTab).toHaveAttribute("title", "Switch to Stitch JSON Spec view");
    expect(copyButton).toHaveAttribute("title", "Copy Code snippet");

    expect(previewTab).toHaveAttribute("aria-controls", "stitch-tabpanel");
    expect(codeTab).toHaveAttribute("aria-controls", "stitch-tabpanel");
    expect(specTab).toHaveAttribute("aria-controls", "stitch-tabpanel");
    expect(screen.getByRole("tabpanel")).toHaveAttribute("id", "stitch-tabpanel");

    fireEvent.click(codeTab);
    expect(previewTab).toHaveAttribute("title", "Switch to Live Preview view");
    expect(codeTab).toHaveAttribute("title", "Viewing TSX Code");
    expect(screen.getByRole("tabpanel")).toHaveAttribute("id", "stitch-tabpanel");
  });

  it("renders matching Security Audit Event Pill live preview when security-badge preset is selected", () => {
    render(<StitchStudio />);
    const securityPresetButton = screen.getByRole("button", {
      name: "Security Audit Event Pill - select preset",
    });
    fireEvent.click(securityPresetButton);

    expect(screen.getByText("Unauthorized API Access Blocked")).toBeInTheDocument();
    expect(screen.getByText("HIGH")).toBeInTheDocument();
  });

  it("uses roving tabIndex for active and inactive tabs", () => {
    render(<StitchStudio />);
    const previewTab = screen.getByRole("tab", { name: /Live Preview/ });
    const codeTab = screen.getByRole("tab", { name: /TSX Code/ });
    const specTab = screen.getByRole("tab", { name: /Stitch JSON Spec/ });

    expect(previewTab).toHaveAttribute("tabIndex", "0");
    expect(codeTab).toHaveAttribute("tabIndex", "-1");
    expect(specTab).toHaveAttribute("tabIndex", "-1");

    fireEvent.click(codeTab);
    expect(previewTab).toHaveAttribute("tabIndex", "-1");
    expect(codeTab).toHaveAttribute("tabIndex", "0");
    expect(specTab).toHaveAttribute("tabIndex", "-1");
  });

  it("navigates tabs using Arrow keys and Home/End keys", () => {
    render(<StitchStudio />);
    const tablist = screen.getByRole("tablist", { name: "Stitch Studio view options" });
    const previewTab = screen.getByRole("tab", { name: /Live Preview/ });
    const codeTab = screen.getByRole("tab", { name: /TSX Code/ });
    const specTab = screen.getByRole("tab", { name: /Stitch JSON Spec/ });

    fireEvent.keyDown(tablist, { key: "ArrowRight" });
    expect(codeTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(tablist, { key: "ArrowRight" });
    expect(specTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(tablist, { key: "ArrowLeft" });
    expect(codeTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(tablist, { key: "Home" });
    expect(previewTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(tablist, { key: "End" });
    expect(specTab).toHaveAttribute("aria-selected", "true");
  });

  it("copies code snippet to clipboard and updates button state", async () => {
    const writeTextMock = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, {
      clipboard: {
        writeText: writeTextMock,
      },
    });

    render(<StitchStudio />);
    const copyBtn = screen.getByRole("button", { name: "Copy Code snippet" });
    fireEvent.click(copyBtn);

    expect(writeTextMock).toHaveBeenCalledTimes(1);
    expect(await screen.findByRole("button", { name: "Copied to clipboard" })).toBeInTheDocument();
  });
});

describe("DisplayMenu", () => {
  it("opens menu on trigger click, auto-focuses first radio item, and navigates via Arrow keys and Home/End", () => {
    const onThemeChange = vi.fn();
    const onDensityChange = vi.fn();

    render(
      <DisplayMenu
        theme="system"
        onThemeChange={onThemeChange}
        density="comfortable"
        onDensityChange={onDensityChange}
        prefersLight={false}
      />
    );

    const trigger = screen.getByRole("button", { name: "Display settings" });
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();

    fireEvent.click(trigger);
    const menu = screen.getByRole("menu", { name: "Display settings" });
    expect(menu).toBeInTheDocument();
    expect(menu).toHaveClass("top-full");

    const menuItems = screen.getAllByRole("menuitemradio");
    expect(menuItems).toHaveLength(6); // 4 themes + 2 densities
    expect(menuItems[0]).toHaveFocus();

    expect(menuItems[0]).toHaveAttribute("title", "Switch theme to Match system");
    expect(menuItems[4]).toHaveAttribute("title", "Switch display density to Comfortable");

    fireEvent.keyDown(menuItems[0], { key: "ArrowDown" });
    expect(menuItems[1]).toHaveFocus();

    fireEvent.keyDown(menuItems[1], { key: "ArrowUp" });
    expect(menuItems[0]).toHaveFocus();

    fireEvent.keyDown(menuItems[0], { key: "End" });
    expect(menuItems[5]).toHaveFocus();

    fireEvent.keyDown(menuItems[5], { key: "Home" });
    expect(menuItems[0]).toHaveFocus();
  });

  it("closes menu popover and restores focus to trigger upon theme or density option selection", () => {
    const onThemeChange = vi.fn();
    const onDensityChange = vi.fn();

    render(
      <DisplayMenu
        theme="system"
        onThemeChange={onThemeChange}
        density="comfortable"
        onDensityChange={onDensityChange}
        prefersLight={false}
      />
    );

    const trigger = screen.getByRole("button", { name: "Display settings" });

    // Test theme selection closes menu and focuses trigger
    fireEvent.click(trigger);
    expect(screen.getByRole("menu")).toBeInTheDocument();
    const lightItem = screen.getByRole("menuitemradio", { name: /Light/ });
    fireEvent.click(lightItem);

    expect(onThemeChange).toHaveBeenCalledWith("light");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();

    // Test density selection closes menu and focuses trigger
    fireEvent.click(trigger);
    expect(screen.getByRole("menu")).toBeInTheDocument();
    const compactItem = screen.getByRole("menuitemradio", { name: /Compact/ });
    fireEvent.click(compactItem);

    expect(onDensityChange).toHaveBeenCalledWith("compact");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });
});

describe("ToastStack", () => {
  it("renders toasts with accessible dismiss buttons containing title attributes", () => {
    const onDismiss = vi.fn();
    render(
      <ToastStack
        toasts={[{ id: 1, tone: "info", message: "Export complete" }]}
        onDismiss={onDismiss}
      />,
    );
    const dismissButton = screen.getByRole("button", { name: "Dismiss notification" });
    expect(dismissButton).toHaveAttribute("title", "Dismiss notification (Esc)");
    fireEvent.click(dismissButton);
    expect(onDismiss).toHaveBeenCalledWith(1);
  });

  it("dismisses the active toast on Escape key press via useToasts hook", () => {
    function TestToastComponent() {
      const { toasts, push, dismiss } = useToasts();
      return (
        <div>
          <button onClick={() => push("info", "Test toast")}>Push Toast</button>
          <ToastStack toasts={toasts} onDismiss={dismiss} />
        </div>
      );
    }

    render(<TestToastComponent />);
    fireEvent.click(screen.getByRole("button", { name: "Push Toast" }));
    expect(screen.getByText("Test toast")).toBeInTheDocument();

    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByText("Test toast")).not.toBeInTheDocument();
  });

  it("leaves the toast alone when a control already consumed the Escape", () => {
    function TestToastComponent() {
      const { toasts, push, dismiss } = useToasts();
      return (
        <div>
          <button onClick={() => push("info", "Test toast")}>Push Toast</button>
          <input
            aria-label="Search"
            onKeyDown={(e) => {
              if (e.key === "Escape") e.preventDefault();
            }}
          />
          <ToastStack toasts={toasts} onDismiss={dismiss} />
        </div>
      );
    }

    render(<TestToastComponent />);
    fireEvent.click(screen.getByRole("button", { name: "Push Toast" }));
    fireEvent.keyDown(screen.getByRole("textbox", { name: "Search" }), { key: "Escape" });
    expect(screen.getByText("Test toast")).toBeInTheDocument();
  });
});

describe("HostedNotice", () => {
  it("renders when activeSource is demo and isDemo is false", () => {
    render(<HostedNotice activeSource="demo" isDemo={false} />);
    expect(screen.getByTestId("hosted-notice")).toBeInTheDocument();
  });

  it("does not render when activeSource is not demo or isDemo is true", () => {
    const { rerender } = render(<HostedNotice activeSource="local" isDemo={false} />);
    expect(screen.queryByTestId("hosted-notice")).not.toBeInTheDocument();

    rerender(<HostedNotice activeSource="demo" isDemo={true} />);
    expect(screen.queryByTestId("hosted-notice")).not.toBeInTheDocument();
  });

  it("can be dismissed by clicking the dismiss button", () => {
    render(<HostedNotice activeSource="demo" isDemo={false} />);
    const dismissBtn = screen.getByRole("button", { name: "Dismiss hosted deployment notice" });
    expect(dismissBtn).toBeInTheDocument();
    expect(dismissBtn).toHaveAttribute("title", "Dismiss hosted deployment notice (Esc)");

    fireEvent.click(dismissBtn);
    expect(screen.queryByTestId("hosted-notice")).not.toBeInTheDocument();
  });

  it("can be dismissed by pressing Escape on the dismiss button", () => {
    render(<HostedNotice activeSource="demo" isDemo={false} />);
    const dismissBtn = screen.getByRole("button", { name: "Dismiss hosted deployment notice" });
    expect(dismissBtn).toBeInTheDocument();

    fireEvent.keyDown(dismissBtn, { key: "Escape" });
    expect(screen.queryByTestId("hosted-notice")).not.toBeInTheDocument();
  });

  it("copies sakthai web setup command to clipboard on copy button click", async () => {
    const writeTextMock = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, {
      clipboard: {
        writeText: writeTextMock,
      },
    });

    render(<HostedNotice activeSource="demo" isDemo={false} />);
    const copyBtn = screen.getByRole("button", {
      name: "Copy sakthai web setup command to clipboard",
    });
    expect(copyBtn).toBeInTheDocument();
    expect(copyBtn).toHaveAttribute("title", "Copy sakthai web setup command to clipboard");

    fireEvent.click(copyBtn);
    expect(writeTextMock).toHaveBeenCalledWith("sakthai web setup");

    expect(
      screen.getByRole("button", { name: "Copied sakthai web setup command" }),
    ).toBeInTheDocument();
  });
});

describe("DemoModeToggle", () => {
  it("includes visible label text in button aria-label for WCAG 2.5.3 compliance", () => {
    const { rerender } = render(<DemoModeToggle isDemo={false} onToggle={vi.fn()} activeSource="local" />);
    const offButton = screen.getByRole("button", { name: /^Sample: OFF/ });
    expect(offButton).toHaveAttribute("aria-label", "Sample: OFF - switch to sample dataset");

    rerender(<DemoModeToggle isDemo={true} onToggle={vi.fn()} activeSource="demo" />);
    const onButton = screen.getByRole("button", { name: /^Sample: ON/ });
    expect(onButton).toHaveAttribute("aria-label", "Sample: ON - switch to live agent data");
  });

  it("reports the source actually in use, inside a live region", () => {
    render(<DemoModeToggle isDemo={false} onToggle={vi.fn()} activeSource="local" />);
    const activeSource = screen.getByTestId("active-source");
    expect(activeSource).toHaveTextContent("Live · local ~/.sakthai");
    expect(activeSource.closest('[role="status"]')).toBe(screen.getByTestId("active-source-status"));
    expect(activeSource).toHaveAttribute(
      "title",
      "Data source: Local runtime directory (~/.sakthai)",
    );
    expect(activeSource).toHaveAttribute(
      "aria-label",
      "Data source: Local runtime directory (~/.sakthai)",
    );
  });

  it("mounts the live region empty before the source is known, then fills it", () => {
    // Screen readers announce changes to a region that already exists; one
    // mounted already filled on the first response is usually read by nobody.
    const { rerender } = render(<DemoModeToggle isDemo={false} onToggle={vi.fn()} activeSource={null} />);
    const region = screen.getByTestId("active-source-status");
    expect(region).toHaveAttribute("role", "status");
    expect(region).toBeEmptyDOMElement();

    rerender(<DemoModeToggle isDemo={false} onToggle={vi.fn()} activeSource="demo" />);
    expect(screen.getByTestId("active-source-status")).toBe(region);
    expect(region).toHaveTextContent("Sample data");
  });

  it("can report demo even while the toggle is off", () => {
    // The honest case: live data was requested but no runtime exists.
    render(<DemoModeToggle isDemo={false} onToggle={vi.fn()} activeSource="demo" />);
    const activeSource = screen.getByTestId("active-source");
    expect(activeSource).toHaveTextContent("Sample data");
    expect(activeSource).toHaveAttribute(
      "title",
      "Data source: Demonstration sample dataset",
    );
    expect(activeSource).toHaveAttribute(
      "aria-label",
      "Data source: Demonstration sample dataset",
    );
    expect(screen.getByRole("button", { name: /switch to sample dataset/i })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
  });

  it("distinguishes the API source", () => {
    render(<DemoModeToggle isDemo={false} onToggle={vi.fn()} activeSource="api" />);
    const activeSource = screen.getByTestId("active-source");
    expect(activeSource).toHaveTextContent("Live · SakThai API");
    expect(activeSource).toHaveAttribute("title", "Data source: Remote SakThai API endpoint");
    expect(activeSource).toHaveAttribute(
      "aria-label",
      "Data source: Remote SakThai API endpoint",
    );
  });

  it("toggles", () => {
    const onToggle = vi.fn();
    render(<DemoModeToggle isDemo={false} onToggle={onToggle} activeSource="local" />);
    fireEvent.click(screen.getByRole("button", { name: /switch to sample dataset/i }));
    expect(onToggle).toHaveBeenCalledWith(true);
  });

  it("omits the badge before the first response", () => {
    render(<DemoModeToggle isDemo={false} onToggle={vi.fn()} activeSource={null} />);
    expect(screen.queryByTestId("active-source")).not.toBeInTheDocument();
  });
});

describe("Route Error Boundary", () => {
  it("renders retry button with type='button', aria-label, and title attributes", () => {
    const reset = vi.fn();
    render(<ErrorBoundary error={new Error("Test failure")} reset={reset} />);

    const button = screen.getByRole("button", { name: "Try re-rendering the dashboard" });
    expect(button).toBeInTheDocument();
    expect(button).toHaveAttribute("type", "button");
    expect(button).toHaveAttribute("title", "Try re-rendering the dashboard");

    fireEvent.click(button);
    expect(reset).toHaveBeenCalledTimes(1);
  });
});

describe("Global Error Boundary", () => {
  it("renders retry button with type='button', aria-label, and title attributes", () => {
    const reset = vi.fn();
    render(<GlobalError error={new Error("Root layout failure")} reset={reset} />);

    const button = screen.getByRole("button", { name: "Try again - re-render the dashboard" });
    expect(button).toBeInTheDocument();
    expect(button).toHaveAttribute("type", "button");
    expect(button).toHaveAttribute("title", "Try re-rendering the dashboard");

    fireEvent.click(button);
    expect(reset).toHaveBeenCalledTimes(1);
  });
});

describe("CommandPalette", () => {
  it("renders combobox search input with complete WAI-ARIA combobox accessibility attributes", () => {
    render(<CommandPalette onClose={vi.fn()} onNavigate={vi.fn()} actions={[]} />);
    const combobox = screen.getByRole("combobox", { name: "Search commands" });
    expect(combobox).toBeInTheDocument();
    expect(combobox).toHaveAttribute("aria-expanded", "true");
    expect(combobox).toHaveAttribute("aria-autocomplete", "list");
    expect(combobox).toHaveAttribute("aria-controls", "command-palette-listbox");
    expect(combobox).toHaveAttribute("aria-activedescendant", `cmd-option-nav-${NAV_ITEMS[0].id}`);
  });

  it("renders an inline reset button when search yields no matches and clears search when clicked", () => {
    render(<CommandPalette onClose={vi.fn()} onNavigate={vi.fn()} actions={[]} />);
    const searchInput = screen.getByRole("combobox", { name: "Search commands" });

    fireEvent.change(searchInput, { target: { value: "nonexistentquery123" } });
    expect(screen.getByText("Nothing matches “nonexistentquery123”.").closest("li")).toBeInTheDocument();

    const resetButton = screen.getByRole("button", { name: "Clear search query and show all commands" });
    expect(resetButton).toBeInTheDocument();
    expect(resetButton).toHaveAttribute("title", "Clear search query (Esc)");
    expect(resetButton).toHaveAttribute("type", "button");

    fireEvent.click(resetButton);
    expect(screen.queryByText("Nothing matches “nonexistentquery123”.")).not.toBeInTheDocument();
    expect(searchInput).toHaveValue("");
  });
});
