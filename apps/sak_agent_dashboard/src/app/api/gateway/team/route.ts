import { NextRequest, NextResponse } from "next/server";

import { CANONICAL_BUILTIN_PIPELINES } from "@/components/pipelines/types";
import {
  SAFE_SLUG_RE,
  getGatewayConfig,
  requireOrchestratorAuth,
  runCliJson,
} from "@/lib/team-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const authError = requireOrchestratorAuth(request);
  if (authError) return authError;

  const { baseUrl, token } = getGatewayConfig();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  // Tier 1: Runtime Gateway
  try {
    const res = await fetch(`${baseUrl}/v1/team/pipelines`, {
      method: "GET",
      headers,
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (res.ok) {
      const data = await res.json();
      const pipelines = Array.isArray(data?.pipelines)
        ? data.pipelines
        : Array.isArray(data)
          ? data
          : CANONICAL_BUILTIN_PIPELINES;
      return NextResponse.json(
        { ok: true, mode: "gateway", count: pipelines.length, pipelines },
        { status: 200 },
      );
    }
  } catch {
    // Gateway unreachable: try local CLI fallback
  }

  // Tier 2: Local Python CLI
  const cli = await runCliJson(["list", "--json"]);
  if (cli.ok && cli.parsed) {
    const pipelines = Array.isArray(cli.parsed)
      ? cli.parsed
      : Array.isArray((cli.parsed as { pipelines?: unknown[] }).pipelines)
        ? (cli.parsed as { pipelines: unknown[] }).pipelines
        : CANONICAL_BUILTIN_PIPELINES;
    return NextResponse.json(
      { ok: true, mode: "local", count: pipelines.length, pipelines },
      { status: 200 },
    );
  }

  // Tier 3: Hosted/Demo canonical built-ins
  return NextResponse.json(
    {
      ok: true,
      mode: "demo",
      count: CANONICAL_BUILTIN_PIPELINES.length,
      pipelines: CANONICAL_BUILTIN_PIPELINES,
    },
    { status: 200 },
  );
}

export async function POST(request: NextRequest) {
  const authError = requireOrchestratorAuth(request);
  if (authError) return authError;

  let body: Record<string, unknown>;
  try {
    body = (await request.json()) as Record<string, unknown>;
  } catch {
    return NextResponse.json(
      { ok: false, status: "error", error: "Invalid JSON request body." },
      { status: 400 },
    );
  }

  const action = typeof body.action === "string" ? body.action.trim().toLowerCase() : "run";
  const specPayload =
    typeof body.pipeline === "object" && body.pipeline !== null
      ? (body.pipeline as Record<string, unknown>)
      : body;

  const { baseUrl, token } = getGatewayConfig();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "application/json",
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  if (action === "save") {
    const slug = typeof specPayload.name === "string" ? specPayload.name.trim() : "";
    if (!SAFE_SLUG_RE.test(slug)) {
      return NextResponse.json(
        {
          ok: false,
          status: "error",
          error: `Invalid pipeline name '${slug}'. Must match ^[a-z0-9][a-z0-9_-]{0,63}$.`,
        },
        { status: 400 },
      );
    }

    // Tier 1: Gateway
    try {
      const res = await fetch(`${baseUrl}/v1/team/pipelines/save`, {
        method: "POST",
        headers,
        body: JSON.stringify(specPayload),
        signal: AbortSignal.timeout(5000),
      });
      const data = await res.json();
      return NextResponse.json(data, { status: res.status });
    } catch {
      // Gateway offline: delegate to local Python CLI (single source of truth for redaction & guardrails)
    }

    const cli = await runCliJson(["save", "-", "--json"], JSON.stringify(specPayload));
    if (cli.parsed && typeof cli.parsed === "object") {
      const obj = cli.parsed as { ok?: boolean; status?: string };
      const status = obj.ok
        ? 200
        : obj.status === "blocked" || obj.status === "forbidden"
          ? 403
          : 400;
      return NextResponse.json(obj, { status });
    }
    return NextResponse.json(
      { ok: false, status: "error", error: cli.stderr || "Unable to save pipeline offline." },
      { status: 502 },
    );
  }

  if (action === "validate") {
    try {
      const res = await fetch(`${baseUrl}/v1/team/pipelines/validate`, {
        method: "POST",
        headers,
        body: JSON.stringify(specPayload),
        signal: AbortSignal.timeout(5000),
      });
      const data = await res.json();
      return NextResponse.json(data, { status: res.status });
    } catch {
      // Fallback to local CLI
    }

    const cli = await runCliJson(["validate", "-", "--json"], JSON.stringify(specPayload));
    if (cli.parsed && typeof cli.parsed === "object") {
      return NextResponse.json(cli.parsed, { status: 200 });
    }
    return NextResponse.json(
      { ok: false, valid: false, errors: [cli.stderr || "Validation unavailable offline."] },
      { status: 502 },
    );
  }

  // Default action: synchronous run proxy
  try {
    const res = await fetch(`${baseUrl}/v1/team/pipelines`, {
      method: "POST",
      headers,
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(30000),
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : String(err);
    return NextResponse.json({ ok: false, status: "error", error: message }, { status: 502 });
  }
}

export async function DELETE(request: NextRequest) {
  const authError = requireOrchestratorAuth(request);
  if (authError) return authError;

  const rawName = request.nextUrl.searchParams.get("name") || "";
  const slug = rawName.trim();
  if (!SAFE_SLUG_RE.test(slug)) {
    return NextResponse.json(
      {
        ok: false,
        status: "error",
        error: `Invalid pipeline name '${rawName}'. Must match ^[a-z0-9][a-z0-9_-]{0,63}$.`,
      },
      { status: 400 },
    );
  }

  const { baseUrl, token } = getGatewayConfig();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  try {
    const res = await fetch(`${baseUrl}/v1/team/pipelines/${encodeURIComponent(slug)}`, {
      method: "DELETE",
      headers,
      signal: AbortSignal.timeout(5000),
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    // Fallback to local CLI
  }

  const cli = await runCliJson(["delete", slug, "--json"]);
  if (cli.parsed && typeof cli.parsed === "object") {
    const obj = cli.parsed as { ok?: boolean; status?: string };
    const status = obj.ok
      ? 200
      : obj.status === "forbidden"
        ? 403
        : obj.status === "not_found"
          ? 404
          : 400;
    return NextResponse.json(obj, { status });
  }
  return NextResponse.json(
    { ok: false, status: "error", error: cli.stderr || "Unable to delete pipeline offline." },
    { status: 502 },
  );
}
