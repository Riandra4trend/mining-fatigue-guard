import { A } from "@mobily/ts-belt";
import { match } from "ts-pattern";
import { ALERT_MESSAGE } from "#/messages";
import type { TMetrics } from "../api/types";
import {
	formatAngle,
	formatCount,
	formatDegrees,
	formatG,
	formatPercent,
	formatSeconds,
	formatSpeed,
} from "../format/number";

const UNIT = {
	SECONDS: "s",
	SHARE: "share",
	DEGREES: "deg",
	DROP: "drop",
	SPEED: "kmh",
	G: "g",
	COUNT: "count",
	RATIO: "ratio",
} as const;
type TUnit = (typeof UNIT)[keyof typeof UNIT];

const METRIC_UNITS: [string, TUnit][] = [
	["peak_closed_s", UNIT.SECONDS],
	["peak_pitch_drop_deg", UNIT.DROP],
	["peak_off_road_s", UNIT.SECONDS],
	["peak_phone_s", UNIT.SECONDS],
	["peak_perclos", UNIT.SHARE],
	["closed_s", UNIT.SECONDS],
	["closure", UNIT.SHARE],
	["perclos", UNIT.SHARE],
	["pitch_rel", UNIT.DEGREES],
	["yaw_rel", UNIT.DEGREES],
	["off_road_s", UNIT.SECONDS],
	["phone_share", UNIT.SHARE],
	["phone_score", UNIT.SHARE],
	["face_missing_s", UNIT.SECONDS],
	["blinks_per_min", UNIT.COUNT],
	["slow_blinks", UNIT.COUNT],
	["yawns", UNIT.COUNT],
	["speed_kmh", UNIT.SPEED],
	["peak_kmh", UNIT.SPEED],
	["limit_kmh", UNIT.SPEED],
	["stopped_s", UNIT.SECONDS],
	["peak_g", UNIT.G],
	["speed_change_kmh", UNIT.SPEED],
	["duration_s", UNIT.SECONDS],
	["baseline_open_ear", UNIT.RATIO],
];

const RATIO_DIGITS = 3;

export type TMetricRow = { key: string; label: string; value: string };

const formatValue = (unit: TUnit, value: number): string =>
	match(unit)
		.with(UNIT.SECONDS, () => formatSeconds(value))
		.with(UNIT.SHARE, () => formatPercent(value))
		.with(UNIT.DEGREES, () => formatDegrees(value))
		.with(UNIT.DROP, () => formatAngle(value))
		.with(UNIT.SPEED, () => formatSpeed(value))
		.with(UNIT.G, () => formatG(value))
		.with(UNIT.COUNT, () => formatCount(Math.round(value)))
		.with(UNIT.RATIO, () => value.toFixed(RATIO_DIGITS))
		.exhaustive();

const LABELS: Record<string, string> = ALERT_MESSAGE.METRIC;

export const metricRows = (metrics: TMetrics): TMetricRow[] => [
	...A.filterMap(METRIC_UNITS, ([key, unit]) => {
		const value = metrics[key];
		const label = LABELS[key];
		return value === undefined || label === undefined
			? undefined
			: { key, label, value: formatValue(unit, value) };
	}),
];
