import { A } from "@mobily/ts-belt";
import { describe, expect, it } from "vitest";
import { ALERT_STATE } from "#/shared/alerts";
import { SEVERITY } from "#/shared/severity";
import { makeAlert } from "#/test/fixtures";
import { isBlinking, isShelved, queueOrder, upsertAlert, waitingCount } from "./queue";

const ACKED = "2026-10-13T15:05:00Z";

describe("queueOrder", (): void => {
	it("puts waiting alarms first, then priority, then fresh before late, then the longest wait", (): void => {
		const alerts = [
			makeAlert({ id: 1, severity: SEVERITY.WARNING, opened_at: "2026-10-13T15:00:00Z" }),
			makeAlert({ id: 2, opened_at: "2026-10-13T15:02:00Z" }),
			makeAlert({ id: 3, opened_at: "2026-10-13T15:01:00Z", late: true }),
			makeAlert({ id: 4, opened_at: "2026-10-13T15:03:00Z", acknowledged_at: ACKED }),
			makeAlert({ id: 5, opened_at: "2026-10-13T14:58:00Z" }),
		];
		expect(A.map(queueOrder(alerts), (alert) => alert.id)).toEqual([5, 2, 3, 1, 4]);
	});
});

describe("upsertAlert", (): void => {
	it("replaces an alert by id and drops it from the queue once it is closed", (): void => {
		const queue = [makeAlert({ id: 1 }), makeAlert({ id: 2, severity: SEVERITY.WARNING })];
		const updated = upsertAlert(
			queue,
			makeAlert({ id: 1, state: ALERT_STATE.ACTIVE_ACKNOWLEDGED, acknowledged_at: ACKED }),
		);
		expect(A.map(updated, (alert) => alert.id)).toEqual([2, 1]);
		const closed = upsertAlert(
			updated,
			makeAlert({ id: 1, state: ALERT_STATE.CLOSED, acknowledged_at: ACKED }),
		);
		expect(A.map(closed, (alert) => alert.id)).toEqual([2]);
		expect(waitingCount(closed)).toBe(1);
	});
});

describe("isBlinking", (): void => {
	it("is true only for unacknowledged critical alarms", (): void => {
		expect(isBlinking(makeAlert())).toBe(true);
		expect(isBlinking(makeAlert({ state: ALERT_STATE.CLEARED_UNACKNOWLEDGED }))).toBe(true);
		expect(isBlinking(makeAlert({ state: ALERT_STATE.ACTIVE_ACKNOWLEDGED }))).toBe(false);
		expect(isBlinking(makeAlert({ severity: SEVERITY.WARNING }))).toBe(false);
	});
});

describe("shelved alerts", (): void => {
	it("leave the queue and stop blinking while the shelf lasts, then come back", (): void => {
		const now = new Date("2026-10-13T15:10:00Z");
		const shelved = makeAlert({ id: 7, shelved_until: "2026-10-13T16:00:00Z" });
		const expired = makeAlert({ id: 8, shelved_until: "2026-10-13T15:00:00Z" });
		expect(isShelved(shelved, now)).toBe(true);
		expect(isShelved(expired, now)).toBe(false);
		const stillShelved = makeAlert({ id: 9, shelved_until: "2999-01-01T00:00:00Z" });
		expect(A.map(upsertAlert([makeAlert({ id: 1 })], stillShelved), (alert) => alert.id)).toEqual([
			1,
		]);
		expect(isBlinking(makeAlert({ shelved_until: "2999-01-01T00:00:00Z" }))).toBe(false);
	});
});
