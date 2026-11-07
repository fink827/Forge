import type { NextConfig } from "next";

const API = process.env.FORGE_API_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // allows a production build alongside a running dev server (NEXT_DIST_DIR=.next-build)
  distDir: process.env.NEXT_DIST_DIR || ".next",
  // The browser only ever talks to Next; the CAD/AI backend (and its API keys) stay server-side.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API}/api/:path*` }];
  },
  experimental: { proxyTimeout: 120_000 },
};

export default nextConfig;
