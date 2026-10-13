import { ACK_ACTION, ALERT_STATE, EVENT_KIND } from "#/shared/alerts";
import { SEVERITY } from "#/shared/severity";
import { fixed, NOT_SET, whole } from "../format/values";
import { ALERT_DETAIL_EN } from "./detail-en";

export const ALERT_MESSAGE_EN = {
	SEVERITY: {
		[SEVERITY.CRITICAL]: "Critical",
		[SEVERITY.WARNING]: "Warning",
		[SEVERITY.INFO]: "Info",
	},
	KIND: {
		[EVENT_KIND.MICROSLEEP]: "Microsleep",
		[EVENT_KIND.HEAD_NOD]: "Head nod",
		[EVENT_KIND.EYES_OFF_ROAD]: "Eyes off road",
		[EVENT_KIND.PHONE_USE]: "Phone in use",
		[EVENT_KIND.PERCLOS_HIGH]: "Rising eye closure (PERCLOS)",
		[EVENT_KIND.SLOW_BLINKS]: "Slow blinks",
		[EVENT_KIND.FREQUENT_YAWNING]: "Frequent yawning",
		[EVENT_KIND.FACE_NOT_VISIBLE]: "Operator not visible",
		[EVENT_KIND.OVERSPEED]: "Overspeed in zone",
		[EVENT_KIND.NO_STOP_ZONE_STOP]: "Stopped in no-stop zone",
		[EVENT_KIND.HARSH_BRAKING]: "Harsh braking",
		[EVENT_KIND.HARSH_ACCELERATION]: "Harsh acceleration",
		[EVENT_KIND.CALIBRATION_SUSPECT]: "Calibration flagged",
	},
	STATE: {
		[ALERT_STATE.ACTIVE_UNACKNOWLEDGED]: "Unacknowledged",
		[ALERT_STATE.CLEARED_UNACKNOWLEDGED]: "Cleared, unacknowledged",
		[ALERT_STATE.ACTIVE_ACKNOWLEDGED]: "Acknowledged",
		[ALERT_STATE.CLOSED]: "Closed",
		[ALERT_STATE.ADVISORY]: "Advisory",
	},
	GUIDANCE: {
		[EVENT_KIND.MICROSLEEP]:
			"Call the operator on the radio now. If there is no clear answer, instruct a stop at the next safe bay and send a relief operator.",
		[EVENT_KIND.HEAD_NOD]:
			"The head dropped with the eyes closing. Call the operator now and plan a stop at the next safe bay.",
		[EVENT_KIND.EYES_OFF_ROAD]:
			"Call the operator and ask them to keep their eyes on the road. Check for a phone or a display fault.",
		[EVENT_KIND.PHONE_USE]:
			"Call the operator and ask them to put the phone away. If it happens again, stop the truck at the next safe bay and talk it through.",
		[EVENT_KIND.PERCLOS_HIGH]:
			"Eye closure is building. Plan a break or an operator swap at the next safe stop.",
		[EVENT_KIND.SLOW_BLINKS]: "Early sign of drowsiness, recorded for the shift review.",
		[EVENT_KIND.FREQUENT_YAWNING]: "Early sign of drowsiness, recorded for the shift review.",
		[EVENT_KIND.FACE_NOT_VISIBLE]:
			"The cab camera cannot see the operator. Call the operator; treat the truck as unmonitored until it reports a face.",
		[EVENT_KIND.OVERSPEED]: "Call the operator and restate the speed limit for this zone.",
		[EVENT_KIND.NO_STOP_ZONE_STOP]:
			"A truck is stopped where stopping is not allowed. Call the operator; if there is no answer, send the nearest light vehicle and hold traffic.",
		[EVENT_KIND.HARSH_BRAKING]: "Recorded for coaching. No action is needed now.",
		[EVENT_KIND.HARSH_ACCELERATION]: "Recorded for coaching. No action is needed now.",
		[EVENT_KIND.CALIBRATION_SUSPECT]:
			"The operator's eyes looked less open than usual at login. The stored baseline is in use.",
	},
	ACTION: {
		[ACK_ACTION.RADIO_CALL]: "Radio call",
		[ACK_ACTION.STOP_TRUCK]: "Stop truck",
		[ACK_ACTION.OPERATOR_SWAP]: "Operator swap",
		[ACK_ACTION.FALSE_ALARM]: "False alarm",
	},
	ACTION_HINT: {
		[ACK_ACTION.RADIO_CALL]: "Spoke to the operator",
		[ACK_ACTION.STOP_TRUCK]: "Truck told to stop safely",
		[ACK_ACTION.OPERATOR_SWAP]: "Relief operator arranged",
		[ACK_ACTION.FALSE_ALARM]: "Nothing was wrong, note what was seen",
	},
	ACKNOWLEDGE: "Acknowledge",
	SEPARATOR: " · ",
	ACKNOWLEDGE_TITLE: "Acknowledge alarm",
	ACKNOWLEDGING: "Saving",
	CANCEL: "Cancel",
	ACTION_LEGEND: "Action taken",
	NOTE_LABEL: "Note",
	NOTE_OPTIONAL: "Optional",
	NOTE_REQUIRED: "Required for a false alarm",
	NOTE_PLACEHOLDER: "What was seen or done",
	RESPONSE: "Suggested response",
	REALARMED: "Re-alarmed",
	CLEARED: "Cleared",
	OPENED: "Opened",
	BACK_TO_LIVE: "Back to live view",
	SUMMARY: {
		eyesClosed: (seconds: number | null): string => `Eyes closed ${fixed(seconds)} s`,
		headDrop: (pitch: number | null): string => `Head dropped ${whole(pitch)}° with eyes closing`,
		lookingAway: (seconds: number | null): string =>
			`Looking away from the road ${fixed(seconds)} s`,
		phoneUse: (seconds: number | null): string =>
			seconds === null || seconds <= 0
				? "Phone in the hand while driving"
				: `Phone in the hand for ${fixed(seconds)} s while driving`,
		perclos: (share: number | null): string =>
			`Eyes closed ${share === null ? NOT_SET : Math.round(share * 100)} % of the last minute`,
		faceMissing: (seconds: number | null): string => `No face in view for ${fixed(seconds, 0)} s`,
		overspeed: (speed: number | null, limit: number | null): string =>
			`${whole(speed)} km/h in a ${whole(limit)} km/h zone`,
		stopped: (seconds: number | null): string => `Stopped for ${fixed(seconds, 0)} s`,
		peakG: (g: number | null): string => `Peak ${fixed(g, 2)} g`,
		slowBlinks: (count: number | null): string => `${whole(count)} slow blinks in a minute`,
		yawns: (count: number | null): string => `${whole(count)} yawns in ten minutes`,
	},
	repeats: (count: number): string => `${count} times`,
	lateBy: (minutes: number): string => `Delivered ${minutes} min late`,
	...ALERT_DETAIL_EN,
} as const;
