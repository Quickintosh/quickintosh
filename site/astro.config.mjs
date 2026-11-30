import { defineConfig } from 'astro/config';
export default defineConfig({
  site: 'https://anglesofsin.github.io',
  base: '/quickintosh',
  output: 'static',
  build: { format: 'file' },
  trailingSlash: 'never',
  devToolbar: { enabled: false },
});
