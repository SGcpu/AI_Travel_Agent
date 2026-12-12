import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  // add the newly added cdn here:
  images: {
    domains: ["cdn.sanity.io"],
  },
};

export default nextConfig;
