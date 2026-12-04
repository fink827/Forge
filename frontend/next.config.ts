import type { NextConfig } from "next";

const API = process.env.FORGE_API_URL || "http://127.0.0.1:8000";

// FORGE_DESKTOP=1 builds the downloadable app's frontend: plain static files (`out/`) that the
// backend serves itself on one localhost port, so there is no Next server and no proxy.
// The website build (no flag) is unchanged. desktop/build.py runs it on a copy of this folder:
// an export always builds through `.next`, which would break a dev server running here.
const DESKTOP = process.env.FORGE_DESKTOP === "1";

const nextConfig: NextConfig = DESKTOP
  ? {
      output: "export",
      // every page becomes <route>/index.html, which the backend's static file server finds
      trailingSlash: true,
    }
  : {
      // allows a production build alongside a running dev server (NEXT_DIST_DIR=.next-build)
      distDir: process.env.NEXT_DIST_DIR || ".next",
      poweredByHeader: false,  // no "X-Powered-By: Next.js": don't advertise the framework
      // no Next.js "N" badge in the corner of the dev server (it showed in screen recordings);
      // error overlays still appear
      devIndicators: false,
      // The browser only ever talks to Next; the CAD/AI backend (and its API keys) stay server-side.
      async rewrites() {
        return [{ source: "/api/:path*", destination: `${API}/api/:path*` }];
      },
      // idle time allowed on a proxied request; a fine verification mesh can be silent for minutes
      experimental: { proxyTimeout: 600_000 },
    };

export default nextConfig;
