import { match } from "ts-pattern";
import { ALERT_MESSAGE } from "#/messages";
import { EVENT_KIND, METRIC } from "#/shared/alerts";
import type { TAlert, TMetrics } from "../api/types";

const value = (metrics: TMetrics, key: string): number | null => metrics[key] ?? null;

export const alertSummary = (alert: TAlert): string | null => {
	const metrics = alert.metrics;
	const pick = (key: string): number | null => value(metrics, key);
	return match(alert.kind)
		.with(EVENT_KIND.MICROSLEEP, () =>
			ALERT_MESSAGE.SUMMARY.eyesClosed(pick(METRIC.PEAK_CLOSED_S) ?? pick(METRIC.CLOSED_S)),
		)
		.with(EVENT_KIND.HEAD_NOD, () => ALERT_MESSAGE.SUMMARY.headDrop(pick(METRIC.PEAK_PITCH_DROP)))
		.with(EVENT_KIND.EYES_OFF_ROAD, () =>
			ALERT_MESSAGE.SUMMARY.lookingAway(pick(METRIC.PEAK_OFF_ROAD_S) ?? pick(METRIC.OFF_ROAD_S)),
		)
		.with(EVENT_KIND.PHONE_USE, () =>
			ALERT_MESSAGE.SUMMARY.phoneUse(pick(METRIC.PEAK_PHONE_S) ?? pick(METRIC.PHONE_S)),
		)
		.with(EVENT_KIND.PERCLOS_HIGH, () =>
			ALERT_MESSAGE.SUMMARY.perclos(pick(METRIC.PEAK_PERCLOS) ?? pick(METRIC.PERCLOS)),
		)
		.with(EVENT_KIND.FACE_NOT_VISIBLE, () =>
			ALERT_MESSAGE.SUMMARY.faceMissing(pick(METRIC.FACE_MISSING_S)),
		)
		.with(EVENT_KIND.OVERSPEED, () =>
			ALERT_MESSAGE.SUMMARY.overspeed(
				pick(METRIC.PEAK_KMH) ?? pick(METRIC.SPEED_KMH),
				pick(METRIC.LIMIT_KMH),
			),
		)
		.with(EVENT_KIND.NO_STOP_ZONE_STOP, () => ALERT_MESSAGE.SUMMARY.stopped(pick(METRIC.STOPPED_S)))
		.with(EVENT_KIND.HARSH_BRAKING, EVENT_KIND.HARSH_ACCELERATION, () =>
			ALERT_MESSAGE.SUMMARY.peakG(pick(METRIC.PEAK_G)),
		)
		.with(EVENT_KIND.SLOW_BLINKS, () => ALERT_MESSAGE.SUMMARY.slowBlinks(pick(METRIC.SLOW_BLINKS)))
		.with(EVENT_KIND.FREQUENT_YAWNING, () => ALERT_MESSAGE.SUMMARY.yawns(pick(METRIC.YAWNS)))
		.with(EVENT_KIND.CALIBRATION_SUSPECT, () => null)
		.exhaustive();
};
