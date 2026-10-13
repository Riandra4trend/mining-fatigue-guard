import { describe, expect, it } from "vitest";
import { ALERT_MESSAGE } from "#/messages";
import { makeAlert } from "#/test/fixtures";
import { alertChips } from "./chips";

describe("alertChips", (): void => {
	it("lists only the facts that apply, never empty chips", (): void => {
		expect(alertChips(makeAlert())).toEqual([]);
		expect(
			alertChips(
				makeAlert({
					occurrences: 3,
					cleared_at: "2026-10-13T15:01:00Z",
					late: true,
					delay_s: 300,
					realarmed: true,
				}),
			),
		).toEqual([
			ALERT_MESSAGE.REALARMED,
			ALERT_MESSAGE.repeats(3),
			ALERT_MESSAGE.CLEARED,
			ALERT_MESSAGE.lateBy(5),
		]);
	});
});
