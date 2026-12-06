import {defineConfig} from '@playwright/test';

export default defineConfig({
 testDir:'./tests',
 use:{baseURL:process.env.JAMJAR_TEST_URL||'http://127.0.0.1:5173'},
});
