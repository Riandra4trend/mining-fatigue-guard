import { D } from "@mobily/ts-belt";
import { match } from "ts-pattern";
import { APP_VERSION, SERVICE_NAME } from "#/shared/app";

const LEVEL = { DEBUG: "debug", INFO: "info", WARN: "warn", ERROR: "error" } as const;
type TLevel = (typeof LEVEL)[keyof typeof LEVEL];
type TFields = Record<string, unknown>;

const MASK = "***";
const SENSITIVE = /token|password|secret|authorization|cookie|name|phone|email/i;

const redact = (fields: TFields): TFields =>
	D.mapWithKey(fields, (key, value) =>
		match(SENSITIVE.test(String(key)))
			.with(true, () => MASK)
			.otherwise(() => value),
	);

const write = (level: TLevel, event: string, fields: TFields): void => {
	const line = JSON.stringify({
		ts: new Date().toISOString(),
		level,
		service: SERVICE_NAME,
		version: APP_VERSION,
		event,
		...redact(fields),
	});
	match(level)
		.with(LEVEL.ERROR, () => console.error(line))
		.with(LEVEL.WARN, () => console.warn(line))
		.otherwise(() => console.info(line));
};

export const logger = {
	info: (event: string, fields: TFields = {}): void => write(LEVEL.INFO, event, fields),
	warn: (event: string, fields: TFields = {}): void => write(LEVEL.WARN, event, fields),
	error: (event: string, fields: TFields = {}): void => write(LEVEL.ERROR, event, fields),
};

export const LOG_EVENT = {
	API_FAILED: "api.request_failed",
	LIVE_CONNECTED: "live.connected",
	LIVE_CLOSED: "live.closed",
	LIVE_BAD_MESSAGE: "live.bad_message",
	RENDER_FAILED: "ui.render_failed",
} as const;
