import { LOCALE } from "#/shared/app";
import { SHIFT } from "#/shared/fleet";
import { LIVE_STATUS } from "#/shared/live";

export const APP_MESSAGE_EN = {
	PRODUCT_NAME: "Fatigue Guard",
	PRODUCT_TAGLINE: "Control room",
	SYNTHETIC_NOTICE: "Synthetic demo data",
	NAV_LABEL: "Main navigation",
	NAV_LIVE: "Live",
	NAV_FLEET: "Fleet",
	NAV_REPORTS: "Shift report",
	NAV_SETTINGS: "Thresholds",
	SIGN_OUT: "Sign out",
	SIGNED_IN_AS: "Signed in as",
	SITE_TIME: "WIB",
	LANGUAGE: "Language",
	LANGUAGE_SHORT: {
		[LOCALE.EN]: "EN",
		[LOCALE.ID]: "ID",
	},
	LANGUAGE_NAME: {
		[LOCALE.EN]: "English",
		[LOCALE.ID]: "Bahasa Indonesia",
	},
	SHIFT: {
		[SHIFT.DAY]: "Day shift",
		[SHIFT.NIGHT]: "Night shift",
	},
	LIVE_STATUS: {
		[LIVE_STATUS.CONNECTING]: "Connecting",
		[LIVE_STATUS.LIVE]: "Live",
		[LIVE_STATUS.RECONNECTING]: "Reconnecting",
	},
	hourOfShift: (hour: number, total: number): string => `Hour ${hour} of ${total}`,
} as const;
