import { defineConfig } from 'vite';
import tailwindcss from '@tailwindcss/vite';
export default defineConfig({plugins:[tailwindcss()],server:{proxy:{'/api':process.env.JAMJAR_BACKEND_URL||'http://127.0.0.1:8000'}}});
