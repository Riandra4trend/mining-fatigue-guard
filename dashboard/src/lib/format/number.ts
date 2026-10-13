import { FORMAT_MESSAGE } from "#/messages";

const PERCENT = 100;

export const formatSpeed = (kmh: number | null): string =>
	kmh === null ? FORMAT_MESSAGE.NOT_SET : `${Math.round(kmh)} ${FORMAT_MESSAGE.KMH}`;

export const formatPercent = (share: number | null, digits = 0): string =>
	share === null
		? FORMAT_MESSAGE.NOT_SET
		: `${(share * PERCENT).toFixed(digits)} ${FORMAT_MESSAGE.PERCENT}`;

export const formatSeconds = (seconds: number | null, digits = 1): string =>
	seconds === null
		? FORMAT_MESSAGE.NOT_SET
		: `${seconds.toFixed(digits)} ${FORMAT_MESSAGE.SECONDS}`;

export const formatCount = (value: number | null): string =>
	value === null ? FORMAT_MESSAGE.NOT_SET : String(value);

export const formatG = (value: number | null): string =>
	value === null ? FORMAT_MESSAGE.NOT_SET : `${value.toFixed(2)} ${FORMAT_MESSAGE.G}`;

export const formatDegrees = (value: number | null): string =>
	value === null
		? FORMAT_MESSAGE.NOT_SET
		: `${value > 0 ? FORMAT_MESSAGE.SIGN_PLUS : FORMAT_MESSAGE.SIGN_NONE}${Math.round(value)}${FORMAT_MESSAGE.DEGREES}`;

export const formatAngle = (value: number | null): string =>
	value === null
		? FORMAT_MESSAGE.NOT_SET
		: `${Math.round(Math.abs(value))}${FORMAT_MESSAGE.DEGREES}`;
