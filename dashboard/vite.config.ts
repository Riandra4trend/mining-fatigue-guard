import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";
import { healthPlugin } from "./build/health-plugin";

const ROOT_PACKAGE = new URL("../package.json", import.meta.url);
const DEFAULT_CENTRAL_URL = "http://127.0.0.1:8000";
const API_PREFIX = "/api";
const ALL_PREFIXES = "";
const ENV_CENTRAL_URL = "VITE_CENTRAL_URL";
const TOKENS_CSS = /tokens\.css/;

type TRootPackage = { version: string };

const rootVersion = (): string =>
	(JSON.parse(readFileSync(ROOT_PACKAGE, "utf-8")) as TRootPackage).version;

export default defineConfig(({ mode }) => {
	const env = loadEnv(mode, fileURLToPath(new URL("..", import.meta.url)), ALL_PREFIXES);
	const target = process.env[ENV_CENTRAL_URL] || env[ENV_CENTRAL_URL] || DEFAULT_CENTRAL_URL;
	const proxy = { [API_PREFIX]: { target, changeOrigin: true, ws: true } };
	const version = rootVersion();

	return {
		plugins: [react(), healthPlugin(version)],
		define: { __APP_VERSION__: JSON.stringify(version) },
		resolve: { alias: { "#": fileURLToPath(new URL("./src", import.meta.url)) } },
		server: { proxy },
		preview: { proxy },
		build: { target: "es2022", sourcemap: false },
		test: {
			environment: "jsdom",
			pool: "vmThreads",
			globals: true,
			setupFiles: ["./src/test/setup.ts"],
			server: { deps: { inline: ["@mobily/ts-belt"] } },
			css: { include: [TOKENS_CSS], modules: { classNameStrategy: "non-scoped" } },
		},
	};
});
