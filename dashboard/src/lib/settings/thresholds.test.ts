import { describe, expect, it } from "vitest";
import { formatThreshold, inputUnit, inputValue, storedValue, thresholdRows } from "./thresholds";

describe("threshold formatting", (): void => {
	it("shows shares as percentages and keeps each unit", (): void => {
		expect(formatThreshold("closed_fraction", 0.8)).toBe("80 %");
		expect(formatThreshold("microsleep_s", 0.5)).toBe("0.5 s");
		expect(formatThreshold("eyes_off_road_yaw_deg", 30)).toBe("30°");
		expect(formatThreshold("phone_detect_hz", 3)).toBe("3 per s");
		expect(formatThreshold("default_speed_limit_kmh", 40)).toBe("40 km/h");
		expect(formatThreshold("reopen_frames", 2)).toBe("2");
	});

	it("edits shares in percent and stores them as fractions", (): void => {
		expect(inputValue("phone_min_share", 0.6)).toBe(60);
		expect(storedValue("phone_min_share", 65)).toBeCloseTo(0.65);
		expect(storedValue("microsleep_s", 0.7)).toBe(0.7);
		expect(inputUnit("perclos_caution")).toBe("%");
	});

	it("lists only the thresholds it has a label for", (): void => {
		const rows = thresholdRows({ microsleep_s: 0.5, not_a_threshold: 3 });
		expect(rows).toEqual([{ key: "microsleep_s", label: "Microsleep after", value: "0.5 s" }]);
	});
});
