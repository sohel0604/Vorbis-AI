import { NextResponse } from "next/server";
import { backendFetch } from "@/lib/backend";

export async function GET() {
  let backend = "unavailable";
  try {
    const response = await backendFetch("/health", { signal: AbortSignal.timeout(2_000) });
    if (response.ok) backend = "ok";
  } catch {
    backend = "unavailable";
  }

  return NextResponse.json({
    service: "vorbis-ai",
    status: backend === "ok" ? "ok" : "degraded",
    backend,
    timestamp: new Date().toISOString(),
  });
}