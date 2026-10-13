import { match } from "ts-pattern";
import { FORMAT_MESSAGE } from "#/messages";
import { ACTIVE_LOCALE } from "#/messages/locale";
import { DATE_LOCALE } from "#/shared/app";
import { ISO_DATE_LOCALE, SITE_TIME_ZONE } from "#/shared/fleet";

const SECONDS_PER_MINUTE = 60;
const SECONDS_PER_HOUR = 3600;
const MS_PER_SECOND = 1000;
const PAD = "0";
const SITE_LOCALE = DATE_LOCALE[ACTIVE_LOCALE];
const pad = (value: number): string => String(Math.floor(value)).padStart(2, PAD);

const clockFormat = new Intl.DateTimeFormat(SITE_LOCALE, {
	timeZone: SITE_TIME_ZONE,
	hour: "2-digit",
	minute: "2-digit",
	second: "2-digit",
	hourCycle: "h23",
});

const shortClockFormat = new Intl.DateTimeFormat(SITE_LOCALE, {
	timeZone: SITE_TIME_ZONE,
	hour: "2-digit",
	minute: "2-digit",
	hourCycle: "h23",
});

const dateFormat = new Intl.DateTimeFormat(SITE_LOCALE, {
	timeZone: SITE_TIME_ZONE,
	day: "2-digit",
	month: "short",
	year: "numeric",
});

const isoDateFormat = new Intl.DateTimeFormat(ISO_DATE_LOCALE, {
	timeZone: SITE_TIME_ZONE,
	year: "numeric",
	month: "2-digit",
	day: "2-digit",
});

export const formatClock = (iso: string | Date): string => clockFormat.format(new Date(iso));
export const formatShortClock = (iso: string | Date): string =>
	shortClockFormat.format(new Date(iso));
export const formatDate = (iso: string | Date): string => dateFormat.format(new Date(iso));
export const siteDate = (moment: Date): string => isoDateFormat.format(moment);

export const secondsBetween = (fromIso: string, now: Date): number =>
	Math.max(0, (now.getTime() - new Date(fromIso).getTime()) / MS_PER_SECOND);

export const formatDuration = (seconds: number | null): string =>
	match(seconds)
		.with(null, () => FORMAT_MESSAGE.NOT_SET)
		.when(
			(value) => value < SECONDS_PER_MINUTE,
			(value) => `${Math.floor(value)} ${FORMAT_MESSAGE.SECONDS}`,
		)
		.when(
			(value) => value < SECONDS_PER_HOUR,
			(value) =>
				`${Math.floor(value / SECONDS_PER_MINUTE)} ${FORMAT_MESSAGE.MINUTES} ${pad(value % SECONDS_PER_MINUTE)} ${FORMAT_MESSAGE.SECONDS}`,
		)
		.otherwise(
			(value) =>
				`${Math.floor(value / SECONDS_PER_HOUR)} ${FORMAT_MESSAGE.HOURS} ${pad((value % SECONDS_PER_HOUR) / SECONDS_PER_MINUTE)} ${FORMAT_MESSAGE.MINUTES}`,
		);

export const formatAge = (fromIso: string, now: Date): string =>
	formatDuration(secondsBetween(fromIso, now));
