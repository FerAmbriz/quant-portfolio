/** @type {import('next').NextConfig} */
// GitHub Pages project site: https://ferambriz.github.io/quant-portfolio/
// Para desarrollo local sin prefijo: BASE_PATH= npm run dev
const basePath = process.env.BASE_PATH ?? "/quant-portfolio";

const nextConfig = {
  output: "export",
  basePath,
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;
