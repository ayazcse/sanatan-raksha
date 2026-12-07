/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Next.js 16 removed the `eslint` key from next.config.js — linting during
  // `next build` is now controlled separately (see package.json's `lint`
  // script, run independently in CI rather than blocking the build).
};

module.exports = nextConfig;
