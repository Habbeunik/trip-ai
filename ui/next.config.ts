import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // TripMind API is proxied via app/api/tripmind/[...path]/route.ts so SSE streams
  // are piped through without buffering (Next.js rewrites buffer the full response).
};

export default nextConfig;
