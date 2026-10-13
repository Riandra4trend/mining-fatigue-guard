import { LOCALE } from "#/shared/app";
import { SHIFT } from "#/shared/fleet";
import { LIVE_STATUS } from "#/shared/live";
import type { TCopy } from "../locale";
import type { APP_MESSAGE_EN } from "./en";

export const APP_MESSAGE_ID = {
	PRODUCT_NAME: "Fatigue Guard",
	PRODUCT_TAGLINE: "Ruang kendali",
	SYNTHETIC_NOTICE: "Data demo sintetis",
	NAV_LABEL: "Navigasi utama",
	NAV_LIVE: "Pantauan",
	NAV_FLEET: "Armada",
	NAV_REPORTS: "Laporan shift",
	NAV_SETTINGS: "Ambang batas",
	SIGN_OUT: "Keluar",
	SIGNED_IN_AS: "Masuk sebagai",
	SITE_TIME: "WIB",
	LANGUAGE: "Bahasa",
	LANGUAGE_SHORT: {
		[LOCALE.EN]: "EN",
		[LOCALE.ID]: "ID",
	},
	LANGUAGE_NAME: {
		[LOCALE.EN]: "English",
		[LOCALE.ID]: "Bahasa Indonesia",
	},
	SHIFT: {
		[SHIFT.DAY]: "Shift siang",
		[SHIFT.NIGHT]: "Shift malam",
	},
	LIVE_STATUS: {
		[LIVE_STATUS.CONNECTING]: "Menghubungkan",
		[LIVE_STATUS.LIVE]: "Langsung",
		[LIVE_STATUS.RECONNECTING]: "Menghubungkan ulang",
	},
	hourOfShift: (hour: number, total: number): string => `Jam ke-${hour} dari ${total}`,
} as const satisfies TCopy<typeof APP_MESSAGE_EN>;
