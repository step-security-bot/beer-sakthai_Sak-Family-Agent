import { NextRequest, NextResponse } from "next/server";

import {
  SAFE_RUN_ID_RE,
  getGatewayConfig,
  requireOrchestratorAuth,
  runCliJson,
} from "@/lib/team-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const authError = requireOrchestratorAuth(request);
  if (authError) return authError;

  const sp = request.nextUrl.searchParams;
  const runId = sp.get("id")?.trim() || null;
  const rawLimit = Number(sp.get("limit") || "25");
  const limit = Number.isFinite(rawLimit) ? Math.max(1, Math.min(100, Math.floor(rawLimit))) : 25;

  if (runId && !SAFE_RUN_ID_RE.test(runId)) {
    return NextResponse.json(
      { ok: false, status: "error", error: `Invalid run_id '${runId}'.` },
      { status: 400 },
    );
  }

  const { baseUrl, token } = getGatewayConfig();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const gatewayEndpoint = runId
    ? `${baseUrl}/v1/team/runs/${encodeURIComponent(runId)}`
    : `${baseUrl}/v1/team/runs?limit=${limit}`;

  // Tier 1: Runtime Gateway
  try {
    const res = await fetch(gatewayEndpoint, {
      method: "GET",
      headers,
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    // Gateway offline: try local CLI fallback
  }

  // Tier 2: Local Python CLI
  const cliArgs = runId
    ? ["runs", "--id", runId, "--json"]
    : ["runs", "--limit", String(limit), "--json"];
  const cli = await runCliJson(cliArgs);
  if (cli.parsed && typeof cli.parsed === "object") {
    const obj = cli.parsed as { ok?: boolean; status?: string };
    const status = obj.ok ? 200 : obj.status === "not_found" ? 404 : 400;
    return NextResponse.json(obj, { status });
  }

  // Tier 3: Hosted/empty fallback
  if (runId) {
    return NextResponse.json(
      { ok: false, status: "not_found", error: `Run '${runId}' not found.` },
      { status: 404 },
    );
  }
  return NextResponse.json({ ok: true, count: 0, runs: [] }, { status: 200 });
}
