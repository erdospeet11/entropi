import { defineConfig } from '@playwright/test';

export default defineConfig({
	use: {
		baseURL: 'http://localhost:5173'
	},
	webServer: [
		{
			command: '../.venv/bin/uvicorn app:app --app-dir ../backend --host 127.0.0.1 --port 8000',
			url: 'http://127.0.0.1:8000/',
			reuseExistingServer: true
		},
		{
			command: 'npm run dev -- --host localhost --port 5173',
			url: 'http://localhost:5173',
			reuseExistingServer: true
		}
	],
	testMatch: '**/*.e2e.{ts,js}'
});
