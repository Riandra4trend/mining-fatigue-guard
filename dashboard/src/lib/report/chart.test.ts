import { describe, expect, it } from "vitest";
import { SEVERITY } from "#/shared/severity";
import { columns, niceMax, PLOT, ticks } from "./chart";

const bucket = (hour: number, critical: number, warning: number, info: number) => ({
	hour,
	starts_at: "2026-10-13T11:00:00Z",
	critical,
	warning,
	info,
});

describe("hour chart geometry", (): void => {
	it("rounds the scale up to clean ticks", (): void => {
		expect(niceMax(7)).toBe(8);
		expect(niceMax(13)).toBe(20);
		expect(ticks(8)).toEqual([0, 2, 4, 6, 8]);
	});

	it("stacks critical at the baseline with a surface gap and rounds only the top segment", (): void => {
		const [column] = columns([bucket(1, 2, 1, 1)], 8);
		expect(column?.segments.map((segment) => segment.severity)).toEqual([
			SEVERITY.CRITICAL,
			SEVERITY.WARNING,
			SEVERITY.INFO,
		]);
		const [critical, warning] = column?.segments ?? [];
		expect(critical?.y + (critical?.height ?? 0)).toBeCloseTo(PLOT.BOTTOM);
		expect((critical?.y ?? 0) - ((warning?.y ?? 0) + (warning?.height ?? 0))).toBeCloseTo(PLOT.GAP);
		expect(column?.segments.map((segment) => segment.top)).toEqual([false, false, true]);
	});

	it("draws nothing for an empty hour", (): void => {
		expect(columns([bucket(2, 0, 0, 0)], 4)[0]?.segments).toEqual([]);
	});
});
