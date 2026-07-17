import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  devIndicators: false,
  typedRoutes: true,
  turbopack: {
    root: __dirname,
  },
};

export default nextConfig;
