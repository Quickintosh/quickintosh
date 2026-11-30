import { defineConfig } from 'astro/config';
export default defineConfig({
  site: 'https://quickintosh.github.io',
  base: '/',
  output: 'static',
  build: { format: 'file' },
  trailingSlash: 'never',
  devToolbar: { enabled: false },
});
