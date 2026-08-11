import { NextResponse } from "next/server";
import { z } from "zod";
import { productSpecSchema } from "@/lib/product-spec";
import { generateProductSpec } from "@/lib/spec-generator";

const requestSchema = z.object({
  transcript: z.string().min(10).max(50_000),
  currentSpec: productSpecSchema,
});

export async function POST(request: Request) {
  try {
    const payload = requestSchema.parse(await request.json());
    const spec = generateProductSpec(payload.transcript, payload.currentSpec);
    return NextResponse.json({ spec, mode: "local" });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return NextResponse.json({ error: "The transcript or product specification is invalid." }, { status: 400 });
    }
    return NextResponse.json({ error: "The specification could not be generated." }, { status: 500 });
  }
}