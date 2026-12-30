/** @type {import('next').NextConfig} */
const backend = process.env.EEFA_BACKEND_URL || "http://127.0.0.1:8000";
module.exports = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
};
