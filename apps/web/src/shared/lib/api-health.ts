import { z } from "zod";

const CheckStateSchema = z.enum(["ok", "error", "not_configured", "not_checked"]);

export const HealthResponseSchema = z.object({
  status: z.literal("ok"),
  service: z.string(),
  version: z.string(),
  environment: z.enum(["development", "test", "production"]),
  demo_mode: z.boolean(),
  cloud_egress_allowed: z.boolean(),
  checks: z.object({
    api: CheckStateSchema,
    database: CheckStateSchema,
    lm_studio: CheckStateSchema,
  }),
  correlation_id: z.string(),
});

export type HealthResponse = z.infer<typeof HealthResponseSchema>;

export type ApiHealthState =
  | { state: "checking" }
  | { state: "online"; payload: HealthResponse }
  | { state: "offline"; reason: string };

export async function fetchApiHealth(
  apiBaseUrl: string,
  signal?: AbortSignal,
): Promise<ApiHealthState> {
  try {
    const response = await fetch(`${apiBaseUrl}/health`, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    });

    if (!response.ok) {
      return { state: "offline", reason: `HTTP ${response.status}` };
    }

    const data: unknown = await response.json();
    const parsed = HealthResponseSchema.safeParse(data);
    if (!parsed.success) {
      return { state: "offline", reason: "Invalid health payload" };
    }

    return { state: "online", payload: parsed.data };
  } catch (error: unknown) {
    if (error instanceof DOMException && error.name === "AbortError") {
      return { state: "checking" };
    }
    return { state: "offline", reason: "API unreachable" };
  }
}
