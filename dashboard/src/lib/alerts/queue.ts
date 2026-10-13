import { A } from "@mobily/ts-belt";
import { match } from "ts-pattern";
import { ALERT_STATE } from "#/shared/alerts";
import { SEVERITY, SEVERITY_RANK } from "#/shared/severity";
import type { TAlert } from "../api/types";

const isWaiting = (alert: TAlert): boolean => alert.acknowledged_at === null;

export const isShelved = (alert: TAlert, now: Date = new Date()): boolean =>
	alert.shelved_until !== null && new Date(alert.shelved_until).getTime() > now.getTime();

export const isOpen = (alert: TAlert): boolean =>
	!isShelved(alert) &&
	match(alert.state)
		.with(ALERT_STATE.CLOSED, ALERT_STATE.ADVISORY, () => false)
		.otherwise(() => true);

export const isBlinking = (alert: TAlert): boolean =>
	alert.severity === SEVERITY.CRITICAL &&
	!isShelved(alert) &&
	match(alert.state)
		.with(ALERT_STATE.ACTIVE_UNACKNOWLEDGED, ALERT_STATE.CLEARED_UNACKNOWLEDGED, () => true)
		.otherwise(() => false);

const compare = (left: TAlert, right: TAlert): number => {
	const waiting = Number(isWaiting(right)) - Number(isWaiting(left));
	const severity = SEVERITY_RANK[right.severity] - SEVERITY_RANK[left.severity];
	const late = Number(left.late) - Number(right.late);
	const age = new Date(left.opened_at).getTime() - new Date(right.opened_at).getTime();
	return waiting || severity || late || (isWaiting(left) ? age : -age);
};

export const queueOrder = (alerts: TAlert[]): TAlert[] => A.sort(alerts, compare) as TAlert[];

export const upsertAlert = (alerts: TAlert[], alert: TAlert): TAlert[] => {
	const others = A.filter(alerts, (item) => item.id !== alert.id) as TAlert[];
	return queueOrder(isOpen(alert) ? [...others, alert] : others);
};

export const waitingCount = (alerts: TAlert[]): number => A.length(A.filter(alerts, isWaiting));
