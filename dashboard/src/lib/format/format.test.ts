import { describe, expect, it } from "vitest";
import { SHIFT } from "#/shared/fleet";
import { formatDegrees, formatPercent, formatSpeed } from "./number";
import { shiftAt } from "./shift";
import { formatClock, formatDuration } from "./time";

describe("time formatting", (): void => {
	it("shows site time (WIB) whatever the browser time zone", (): void => {
		expect(formatClock("2026-10-13T15:42:07Z")).toBe("22:42:07");
	});

	it("formats durations with padded minutes and seconds", (): void => {
		expect(formatDuration(42)).toBe("42 s");
		expect(formatDuration(134)).toBe("2 min 14 s");
		expect(formatDuration(3720)).toBe("1 h 02 min");
		expect(formatDuration(null)).toBe("-");
	});
});

describe("number formatting", (): void => {
	it("keeps units and a placeholder for missing values", (): void => {
		expect(formatSpeed(23.6)).toBe("24 km/h");
		expect(formatPercent(0.184)).toBe("18 %");
		expect(formatDegrees(-16.4)).toBe("-16°");
		expect(formatDegrees(5)).toBe("+5°");
		expect(formatSpeed(null)).toBe("-");
	});
});

describe("shiftAt", (): void => {
	it("puts 23:30 and 04:10 WIB in the night shift that started at 18:00", (): void => {
		expect(shiftAt(new Date("2026-10-13T16:30:00Z"))).toEqual({
			shift: SHIFT.NIGHT,
			hour: 6,
			total: 12,
			day: "2026-10-13",
		});
		expect(shiftAt(new Date("2026-10-13T21:10:00Z"))).toEqual({
			shift: SHIFT.NIGHT,
			hour: 11,
			total: 12,
			day: "2026-10-13",
		});
	});

	it("puts 06:00 WIB in the first hour of the day shift", (): void => {
		expect(shiftAt(new Date("2026-10-13T23:00:00Z"))).toEqual({
			shift: SHIFT.DAY,
			hour: 1,
			total: 12,
			day: "2026-10-14",
		});
	});
});
