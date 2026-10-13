import { writeFileSync } from "node:fs";
import type { IncomingMessage, ServerResponse } from "node:http";
import { join } from "node:path";

import type { Plugin, PreviewServer, Rolldown, ViteDevServer } from "vite";

const HEALTH_PATH = "/health";
const HEALTH_FILE = "health.json";
const JSON_TYPE = "application/json";
const CONTENT_TYPE = "Content-Type";
const SERVICE = "dashboard";
const STATUS_OK = "ok";
const PLUGIN_NAME = "fatigue-guard-health";
const DEFAULT_OUT_DIR = "dist";

const healthBody = (version: string): string =>
	JSON.stringify({ status: STATUS_OK, service: SERVICE, version });

export const healthPlugin = (version: string): Plugin => {
	const answer = (_request: IncomingMessage, response: ServerResponse): void => {
		response.setHeader(CONTENT_TYPE, JSON_TYPE);
		response.end(healthBody(version));
	};
	return {
		name: PLUGIN_NAME,
		configureServer: (server: ViteDevServer): void => {
			server.middlewares.use(HEALTH_PATH, answer);
		},
		configurePreviewServer: (server: PreviewServer): void => {
			server.middlewares.use(HEALTH_PATH, answer);
		},
		writeBundle: (options: Rolldown.NormalizedOutputOptions): void => {
			writeFileSync(join(options.dir ?? DEFAULT_OUT_DIR, HEALTH_FILE), healthBody(version));
		},
	};
};
