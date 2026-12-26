import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV !== "production";

function resolveApiOrigin(raw: string | undefined): string | null {
  const cleaned = raw?.trim();
  if (!cleaned || cleaned.includes("*")) {
    return null;
  }
  try {
    const parsed = new URL(cleaned);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
      return null;
    }
    return parsed.origin;
  } catch {
    return null;
  }
}

const configuredApiOrigin = resolveApiOrigin(process.env.NEXT_PUBLIC_API_BASE_URL);
const connectSrcSources = ["'self'"];
if (isDev || !configuredApiOrigin) {
  connectSrcSources.push("http://127.0.0.1:8000", "http://localhost:8000");
}
if (configuredApiOrigin && !connectSrcSources.includes(configuredApiOrigin)) {
  connectSrcSources.push(configuredApiOrigin);
}

const scriptSrc = isDev
  ? "script-src 'self' 'unsafe-inline' 'unsafe-eval'"
  : "script-src 'self' 'unsafe-inline'";

const cspHeader = [
  "default-src 'self'",
  scriptSrc,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  `connect-src ${connectSrcSources.join(" ")}`,
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join("; ");

const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "no-referrer" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  { key: "Content-Security-Policy", value: cspHeader },
];

const nextConfig: NextConfig = {
  output: "standalone",
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: securityHeaders,
      },
    ];
  },
};

export default nextConfig;
