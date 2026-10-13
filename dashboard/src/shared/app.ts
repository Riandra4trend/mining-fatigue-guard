export const ROUTE = {
	HOME: "/",
	SIGN_IN: "/sign-in",
	LIVE: "/live",
	ALERT: "/alerts/$alertId",
	FLEET: "/fleet",
	REPORTS: "/reports",
	SETTINGS: "/settings",
	STATUS: "/status",
} as const;

export const STORAGE_KEY = {
	TOKEN: "fatigue-guard.token",
	LOCALE: "fatigue-guard.locale",
} as const;

export const APP_VERSION: string = __APP_VERSION__;
export const SERVICE_NAME = "dashboard";
export const ASSET = { LOGO: "/favicon.svg" } as const;
export const GLOBAL_CLASS = {
	BLINK: "alarm-blink",
	NUM: "num",
	HIDDEN: "visually-hidden",
} as const;
export const HEALTH_OK = "ok";

export const TIMING = {
	CLOCK_TICK_MS: 1000,
	REFETCH_MS: 30_000,
	RECONNECT_MIN_MS: 1000,
	RECONNECT_MAX_MS: 15_000,
	STALE_MS: 10_000,
} as const;

export const LOCALE = {
	EN: "en",
	ID: "id",
} as const;
export type TLocale = (typeof LOCALE)[keyof typeof LOCALE];
export const LOCALES: TLocale[] = [LOCALE.EN, LOCALE.ID];

export const DATE_LOCALE: Record<TLocale, string> = {
	[LOCALE.EN]: "en-GB",
	[LOCALE.ID]: "id-ID",
};
