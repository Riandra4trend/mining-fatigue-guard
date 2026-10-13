import { match } from "ts-pattern";
import {
	CONNECTIVITY,
	OPERATOR_STATE,
	type TConnectivity,
	type TOperatorState,
} from "#/shared/fleet";
import { SEVERITY, STATUS_TONE, type TSeverity, type TStatusTone } from "#/shared/severity";

export const severityTone = (severity: TSeverity): TStatusTone =>
	match(severity)
		.with(SEVERITY.CRITICAL, () => STATUS_TONE.CRITICAL)
		.with(SEVERITY.WARNING, () => STATUS_TONE.WARNING)
		.with(SEVERITY.INFO, () => STATUS_TONE.INFO)
		.exhaustive();

export const stateTone = (state: TOperatorState): TStatusTone =>
	match(state)
		.with(OPERATOR_STATE.ALARM, () => STATUS_TONE.CRITICAL)
		.with(OPERATOR_STATE.CAUTION, () => STATUS_TONE.WARNING)
		.with(OPERATOR_STATE.NORMAL, () => STATUS_TONE.NORMAL)
		.with(OPERATOR_STATE.CALIBRATING, () => STATUS_TONE.INFO)
		.with(OPERATOR_STATE.UNKNOWN, () => STATUS_TONE.UNKNOWN)
		.exhaustive();

export const linkTone = (link: TConnectivity): TStatusTone =>
	match(link)
		.with(CONNECTIVITY.ONLINE, () => STATUS_TONE.NORMAL)
		.with(CONNECTIVITY.DELAYED, () => STATUS_TONE.WARNING)
		.with(CONNECTIVITY.OFFLINE, () => STATUS_TONE.UNKNOWN)
		.exhaustive();
