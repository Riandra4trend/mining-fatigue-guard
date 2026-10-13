import { A } from "@mobily/ts-belt";
import { ALERT_MESSAGE } from "#/messages";
import type { TAlert } from "../api/types";

const SECONDS_PER_MINUTE = 60;

const isChip = (chip: string | null): chip is string => chip !== null;

export const alertChips = (alert: TAlert): string[] => [
	...A.filter(
		[
			alert.realarmed ? ALERT_MESSAGE.REALARMED : null,
			alert.occurrences > 1 ? ALERT_MESSAGE.repeats(alert.occurrences) : null,
			alert.cleared_at !== null ? ALERT_MESSAGE.CLEARED : null,
			alert.late
				? ALERT_MESSAGE.lateBy(Math.max(1, Math.round(alert.delay_s / SECONDS_PER_MINUTE)))
				: null,
		],
		isChip,
	),
];
