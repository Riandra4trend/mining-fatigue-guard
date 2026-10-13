import { A, D } from "@mobily/ts-belt";
import { match } from "ts-pattern";
import { FORMAT_MESSAGE } from "#/messages";
import { THRESHOLD_LABEL } from "#/messages/settings/fields";
import type { TThresholdGroup } from "../api/types";
import { formatPercent } from "../format/number";

const SUFFIX = {
	SECONDS: "_s",
	SPEED: "_kmh",
	DEGREES: "_deg",
	METRES: "_m",
	G: "_g",
	HZ: "_hz",
} as const;

const SHARE_KEYS: string[] = [
	"closed_fraction",
	"reopen_fraction",
	"perclos_caution",
	"perclos_clear",
	"perclos_min_coverage",
	"calibration_min_face_ratio",
	"baseline_drift_ratio",
	"phone_min_score",
	"phone_min_share",
];

const PERCENT = 100;
const INPUT_DIGITS = 4;
const LABELS: Record<string, string> = THRESHOLD_LABEL;

export type TThresholdRow = { key: string; label: string; value: string };

export const isShareKey = (key: string): boolean => A.includes(SHARE_KEYS, key);

export const inputUnit = (key: string): string =>
	match(key)
		.when(isShareKey, () => FORMAT_MESSAGE.PERCENT)
		.when(
			(name) => name.endsWith(SUFFIX.SPEED),
			() => FORMAT_MESSAGE.KMH,
		)
		.when(
			(name) => name.endsWith(SUFFIX.DEGREES),
			() => FORMAT_MESSAGE.DEGREES,
		)
		.when(
			(name) => name.endsWith(SUFFIX.METRES),
			() => FORMAT_MESSAGE.METRES,
		)
		.when(
			(name) => name.endsWith(SUFFIX.G),
			() => FORMAT_MESSAGE.G,
		)
		.when(
			(name) => name.endsWith(SUFFIX.HZ),
			() => FORMAT_MESSAGE.PER_SECOND,
		)
		.when(
			(name) => name.endsWith(SUFFIX.SECONDS),
			() => FORMAT_MESSAGE.SECONDS,
		)
		.otherwise(() => FORMAT_MESSAGE.SIGN_NONE);

export const formatThreshold = (key: string, value: number): string =>
	match(inputUnit(key))
		.when(
			() => isShareKey(key),
			() => formatPercent(value),
		)
		.with(FORMAT_MESSAGE.SIGN_NONE, () => String(value))
		.with(FORMAT_MESSAGE.DEGREES, (unit) => `${value}${unit}`)
		.otherwise((unit) => `${value} ${unit}`);

export const inputValue = (key: string, value: number): number =>
	isShareKey(key) ? Number((value * PERCENT).toFixed(INPUT_DIGITS)) : value;

export const storedValue = (key: string, input: number): number =>
	isShareKey(key) ? input / PERCENT : input;

export const thresholdRows = (group: TThresholdGroup): TThresholdRow[] => [
	...A.filterMap(D.toPairs(group), ([key, value]) => {
		const label = LABELS[key];
		return label === undefined ? undefined : { key, label, value: formatThreshold(key, value) };
	}),
];
