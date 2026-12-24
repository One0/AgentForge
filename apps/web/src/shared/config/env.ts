import { z } from "zod";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

function isSafeHttpOrigin(raw: string): boolean {
  if (raw.includes("*")) {
    return false;
  }
  try {
    const parsed = new URL(raw);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

const PublicEnvSchema = z.object({
  apiBaseUrl: z
    .string()
    .trim()
    .transform((value) => value.replace(/\/+$/, ""))
    .refine(isSafeHttpOrigin, {
      message: "NEXT_PUBLIC_API_BASE_URL must be a valid http(s) URL without wildcards.",
    }),
  demoMode: z.boolean(),
});

export type PublicEnv = z.infer<typeof PublicEnvSchema>;

export function parsePublicEnv(input: {
  NEXT_PUBLIC_API_BASE_URL?: string | undefined;
  NEXT_PUBLIC_DEMO_MODE?: string | undefined;
}): PublicEnv {
  const rawUrl = input.NEXT_PUBLIC_API_BASE_URL?.trim() || DEFAULT_API_BASE_URL;
  const rawDemo = input.NEXT_PUBLIC_DEMO_MODE?.trim().toLowerCase();
  const demoMode = rawDemo === "false" ? false : true;

  const parsed = PublicEnvSchema.safeParse({
    apiBaseUrl: rawUrl,
    demoMode,
  });

  if (!parsed.success) {
    return {
      apiBaseUrl: DEFAULT_API_BASE_URL,
      demoMode: true,
    };
  }

  return parsed.data;
}

export const publicEnv: PublicEnv = parsePublicEnv({
  NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL,
  NEXT_PUBLIC_DEMO_MODE: process.env.NEXT_PUBLIC_DEMO_MODE,
});
