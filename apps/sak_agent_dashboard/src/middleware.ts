import { NextResponse, type NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  if (request.nextUrl.pathname === "/api/health") return NextResponse.next();

  const expected = process.env.SAKTHAI_DASHBOARD_TOKEN?.trim();
  if (!expected) {
    return NextResponse.json(
      { ok: false, error: "Dashboard authentication is not configured." },
      { status: 503 },
    );
  }

  const authorization = request.headers.get("authorization") ?? "";
  const bearer = authorization.match(/^Bearer\s+(.+)$/i)?.[1]?.trim();
  const cookie = request.cookies.get("sakthai_dashboard_token")?.value;
  if (bearer === expected || cookie === expected) return NextResponse.next();
  return NextResponse.json({ ok: false, error: "Unauthorized" }, { status: 401 });
}

export const config = { matcher: ["/api/:path*"] };
