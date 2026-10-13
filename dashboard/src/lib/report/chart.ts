import { A } from "@mobily/ts-belt";
import { SEVERITY, type TSeverity } from "#/shared/severity";
import type { THourBucket } from "../api/types";

export const PLOT = {
	WIDTH: 720,
	HEIGHT: 250,
	LEFT: 40,
	RIGHT: 712,
	TOP: 22,
	BOTTOM: 206,
	BAR: 22,
	GAP: 2,
	RADIUS: 4,
} as const;

export const STACK_ORDER: TSeverity[] = [SEVERITY.CRITICAL, SEVERITY.WARNING, SEVERITY.INFO];

export type TSegment = {
	severity: TSeverity;
	y: number;
	height: number;
	top: boolean;
	value: number;
};
export type TColumn = { bucket: THourBucket; x: number; segments: TSegment[]; total: number };

const NICE_STEPS = [1, 2, 5, 10, 20, 50, 100];
const PATH_CLOSE = "Z";
const PATH_SEPARATOR = " ";
const TICK_COUNT = 4;

export const niceMax = (value: number): number => {
	const step = A.find(NICE_STEPS, (candidate) => candidate * TICK_COUNT >= value) ?? 100;
	return Math.max(step * TICK_COUNT, TICK_COUNT);
};

export const ticks = (max: number): number[] => [
	...A.makeWithIndex(TICK_COUNT + 1, (index) => (max / TICK_COUNT) * index),
];

export const yOf = (value: number, max: number): number =>
	PLOT.BOTTOM - (value / max) * (PLOT.BOTTOM - PLOT.TOP);

const bandWidth = (count: number): number => (PLOT.RIGHT - PLOT.LEFT) / Math.max(1, count);

export const columnCenter = (index: number, count: number): number =>
	PLOT.LEFT + bandWidth(count) * (index + 0.5);

const countOf = (bucket: THourBucket, severity: TSeverity): number => bucket[severity];

export const columns = (buckets: THourBucket[], max: number): TColumn[] =>
	A.mapWithIndex(buckets, (index, bucket) => {
		const present = A.filter(STACK_ORDER, (severity) => countOf(bucket, severity) > 0);
		const segments = A.reduceWithIndex(present, [] as TSegment[], (acc, severity, position) => {
			const below = A.reduce(acc, 0, (sum, segment) => sum + segment.value);
			const value = countOf(bucket, severity);
			const bottom = yOf(below, max) - (position > 0 ? PLOT.GAP : 0);
			const top = yOf(below + value, max);
			return [
				...acc,
				{
					severity,
					value,
					y: top,
					height: Math.max(1, bottom - top),
					top: position === present.length - 1,
				},
			];
		});
		return {
			bucket,
			x: columnCenter(index, buckets.length),
			segments,
			total: bucket.critical + bucket.warning + bucket.info,
		};
	}) as TColumn[];

export const segmentPath = (x: number, segment: TSegment): string => {
	const left = x - PLOT.BAR / 2;
	const right = x + PLOT.BAR / 2;
	const bottom = segment.y + segment.height;
	const radius = segment.top ? Math.min(PLOT.RADIUS, segment.height) : 0;
	return A.join(
		[
			`M${left},${bottom}`,
			`L${left},${segment.y + radius}`,
			`Q${left},${segment.y} ${left + radius},${segment.y}`,
			`L${right - radius},${segment.y}`,
			`Q${right},${segment.y} ${right},${segment.y + radius}`,
			`L${right},${bottom}`,
			PATH_CLOSE,
		],
		PATH_SEPARATOR,
	);
};
