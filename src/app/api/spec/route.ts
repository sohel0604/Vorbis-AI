import { NextResponse } from "next/server";
import { z } from "zod";
import { backendFetch } from "@/lib/backend";
import { productSpecSchema } from "@/lib/product-spec";
import { generateProductSpec } from "@/lib/spec-generator";

const requestSchema = z.object({
  transcript: z.string().min(10).max(50_000),
  currentSpec: productSpecSchema,
});

export async function POST(request: Request) {
  try {
    const payload = requestSchema.parse(await request.json());
    try {
      const response = await backendFetch("/v1/specs/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const result = await response.json();
      return NextResponse.json(result, { status: response.status });
    } catch (error) {
      if (process.env.NODE_ENV === "production") throw error;
      const spec = generateProductSpec(payload.transcript, payload.currentSpec);
      return NextResponse.json({ spec, mode: "local", provider: "typescript-fallback" });
    }
  } catch (error) {
    if (error instanceof z.ZodError) {
      return NextResponse.json({ error: "The transcript or product specification is invalid." }, { status: 400 });
    }
    return NextResponse.json({ error: "The specification could not be generated." }, { status: 500 });
  }
}