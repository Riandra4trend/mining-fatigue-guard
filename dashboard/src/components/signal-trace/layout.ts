import { A } from "@mobily/ts-belt";
import type { TSignalTrace } from "#/lib/api/types";
import { linearScale, type TScale, type TTracePoint, tracePoints } from "#/lib/charts/trace";

export const FRAME = {
	WIDTH: 640,
	HEIGHT: 236,
	LEFT: 46,
	RIGHT: 628,
	CLOSURE_TOP: 26,
	CLOSURE_BOTTOM: 112,
	PITCH_TOP: 146,
	PITCH_BOTTOM: 206,
	AXIS_Y: 226,
} as const;

const PITCH_FLOOR = -25;
const PITCH_CEILING = 10;
const TICK_STEP_S = 2;

export type TTraceLayout = {
	points: TTracePoint[];
	closure: TScale;
	pitch: TScale;
	pitchDomain: [number, number];
	ticks: number[];
	x: (t: number) => number;
	tFromX: (x: number) => number;
};

export const traceLayout = (trace: TSignalTrace): TTraceLayout => {
	const points = tracePoints(trace);
	const start = A.head(points)?.t ?? -1;
	const end = Math.max(0, A.last(points)?.t ?? 0);
	const x = linearScale([start, end], [FRAME.LEFT, FRAME.RIGHT]);
	const pitches = A.filterMap(points, (point) => point.pitch);
	const pitchDomain: [number, number] = [
		Math.min(PITCH_FLOOR, ...pitches),
		Math.max(PITCH_CEILING, ...pitches),
	];
	const ticks = [
		...A.filter(
			A.makeWithIndex(Math.floor((end - start) / TICK_STEP_S) + 1, (index) => -index * TICK_STEP_S),
			(tick) => tick >= start,
		),
	];
	return {
		points,
		x,
		tFromX: linearScale([FRAME.LEFT, FRAME.RIGHT], [start, end]),
		closure: { x, y: linearScale([0, 1], [FRAME.CLOSURE_BOTTOM, FRAME.CLOSURE_TOP]) },
		pitch: { x, y: linearScale(pitchDomain, [FRAME.PITCH_BOTTOM, FRAME.PITCH_TOP]) },
		pitchDomain,
		ticks,
	};
};
