/** @type {import('next').NextConfig} */
const nextConfig = {
  // Add this to fix the turbopack error
  turbopack: {
    root: __dirname
  },
  // Rest of your config...
};

module.exports = nextConfig;