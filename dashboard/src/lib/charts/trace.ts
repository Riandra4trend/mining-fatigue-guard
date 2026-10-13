import { A } from "@mobily/ts-belt";
import { match, P } from "ts-pattern";
import type { TSignalTrace } from "../api/types";

export type TTracePoint = { t: number; closure: number | null; pitch: number | null };
export type TRun = { alert: boolean; xy: string[]; gap: boolean };
export type TScale = { x: (t: number) => number; y: (value: number) => number };
export type TSeriesPick = (point: TTracePoint) => number | null;

const CLOSED_SHARE = 0.8;

export const isClosed = (value: number): boolean => value >= CLOSED_SHARE;
export const never = (): boolean => false;

export const tracePoints = (trace: TSignalTrace): TTracePoint[] =>
	A.mapWithIndex(trace.closure, (index, closure) => ({
		t: trace.offsets_s?.[index] ?? trace.start_offset_s + index / trace.hz,
		closure,
		pitch: trace.pitch_deg[index] ?? null,
	})) as TTracePoint[];

export const linearScale =
	(domain: [number, number], range: [number, number]): ((value: number) => number) =>
	(value: number): number =>
		range[0] + ((value - domain[0]) / (domain[1] - domain[0] || 1)) * (range[1] - range[0]);

const GAP: TRun = { alert: false, xy: [], gap: true };

const extend = (runs: TRun[], xy: string, alert: boolean): TRun[] => {
	const last = A.last(runs);
	return match(last)
		.with(P.nullish, () => [...runs, { alert, xy: [xy], gap: false }])
		.with({ gap: true }, () => [...runs, { alert, xy: [xy], gap: false }])
		.with({ alert }, (run) => [...A.take(runs, runs.length - 1), { ...run, xy: [...run.xy, xy] }])
		.otherwise((run) => [...runs, { alert, xy: [A.last(run.xy) ?? xy, xy], gap: false }]);
};

export const runs = (
	points: TTracePoint[],
	pick: TSeriesPick,
	scale: TScale,
	isAlert: (value: number) => boolean,
): TRun[] =>
	A.filter(
		A.reduce(points, [] as TRun[], (acc, point) => {
			const value = pick(point);
			return value === null
				? [...acc, GAP]
				: extend(
						acc,
						`${scale.x(point.t).toFixed(1)},${scale.y(value).toFixed(1)}`,
						isAlert(value),
					);
		}),
		(run) => !run.gap && run.xy.length > 1,
	) as TRun[];

export const nearestIndex = (points: TTracePoint[], t: number): number =>
	A.reduceWithIndex(points, 0, (best, point, index) =>
		Math.abs(point.t - t) < Math.abs((points[best]?.t ?? Number.POSITIVE_INFINITY) - t)
			? index
			: best,
	);
