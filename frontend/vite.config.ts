import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const versionJsonPath = path.resolve(__dirname, '../version.json');
const pkgJsonPath = path.resolve(__dirname, './package.json');

const fallbackCopyright = {
  author: 'Alex Lignola',
  year: 2026,
  notice: 'Created by Alex Lignola - © 2026 DISK MONITOR - All rights reserved.',
  links: [
    { label: 'YouTube — @AngoloInformatico', url: 'https://www.youtube.com/@AngoloInformatico' },
    { label: 'GitHub — AngoloInformatico', url: 'https://github.com/AngoloInformatico' },
    { label: 'GitHub Repositories', url: 'https://github.com/AngoloInformatico?tab=repositories' },
  ],
};

let versionData: { name?: string; version?: string; copyright?: typeof fallbackCopyright };
if (fs.existsSync(versionJsonPath)) {
  versionData = JSON.parse(fs.readFileSync(versionJsonPath, 'utf-8'));
} else {
  const pkg = JSON.parse(fs.readFileSync(pkgJsonPath, 'utf-8'));
  versionData = { name: 'Disk Monitor', version: pkg.version || '0.1.6', copyright: fallbackCopyright };
}

export default defineConfig({
  plugins: [react()],
  define: {
    __APP_VERSION__: JSON.stringify(versionData.version || '0.1.6'),
    __APP_NAME__: JSON.stringify(versionData.name || 'Disk Monitor'),
    __APP_COPYRIGHT__: JSON.stringify(versionData.copyright || fallbackCopyright),
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8005',
        changeOrigin: true,
      },
    },
  },
});
