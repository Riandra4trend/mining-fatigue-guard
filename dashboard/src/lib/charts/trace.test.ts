import { describe, expect, it } from "vitest";
import { isClosed, linearScale, nearestIndex, runs, tracePoints } from "./trace";

const trace = {
	hz: 5,
	start_offset_s: -1.2,
	closure: [0, 0.1, 0.9, 1, null, 0.95, 0.2],
	pitch_deg: [0, -1, -6, -12, null, -14, -2],
	yaw_deg: [0, 0, 0, 0, null, 0, 0],
};

describe("signal trace runs", (): void => {
	it("splits the closure line where the eyes cross the closed threshold and at gaps", (): void => {
		const points = tracePoints(trace);
		const scale = { x: linearScale([-1.2, 0], [0, 120]), y: linearScale([0, 1], [100, 0]) };
		const result = runs(points, (point) => point.closure, scale, isClosed);
		expect(result.map((run) => run.alert)).toEqual([false, true, false]);
		expect(result[0]?.xy).toHaveLength(2);
		expect(result[1]?.xy).toHaveLength(3);
		expect(result[1]?.xy[0]).toBe(result[0]?.xy.at(-1));
	});

	it("finds the sample nearest to a pointer time", (): void => {
		const points = tracePoints(trace);
		expect(nearestIndex(points, -0.75)).toBe(2);
		expect(points[0]?.t).toBeCloseTo(-1.2);
	});
});

describe("trace offsets", (): void => {
	it("uses each sample's own offset, so a camera gap stays a gap", (): void => {
		const points = tracePoints({ ...trace, offsets_s: [-2.6, -2.4, -2.2, -0.6, -0.4, -0.2, 0] });
		expect(points[3]?.t).toBeCloseTo(-0.6);
		expect(points[6]?.t).toBe(0);
	});
});
