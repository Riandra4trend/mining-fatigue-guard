export const ALERT_STATE = {
	ACTIVE_UNACKNOWLEDGED: "active_unacknowledged",
	CLEARED_UNACKNOWLEDGED: "cleared_unacknowledged",
	ACTIVE_ACKNOWLEDGED: "active_acknowledged",
	CLOSED: "closed",
	ADVISORY: "advisory",
} as const;
export type TAlertState = (typeof ALERT_STATE)[keyof typeof ALERT_STATE];

export const EVENT_KIND = {
	MICROSLEEP: "microsleep",
	HEAD_NOD: "head_nod",
	EYES_OFF_ROAD: "eyes_off_road",
	PHONE_USE: "phone_use",
	PERCLOS_HIGH: "perclos_high",
	SLOW_BLINKS: "slow_blinks",
	FREQUENT_YAWNING: "frequent_yawning",
	FACE_NOT_VISIBLE: "face_not_visible",
	OVERSPEED: "overspeed",
	NO_STOP_ZONE_STOP: "no_stop_zone_stop",
	HARSH_BRAKING: "harsh_braking",
	HARSH_ACCELERATION: "harsh_acceleration",
	CALIBRATION_SUSPECT: "calibration_suspect",
} as const;
export type TEventKind = (typeof EVENT_KIND)[keyof typeof EVENT_KIND];

export const EVENT_TYPE = {
	EPISODE_OPENED: "episode_opened",
	EPISODE_UPDATED: "episode_updated",
	EPISODE_CLEARED: "episode_cleared",
	RECORD: "record",
} as const;
export type TEventType = (typeof EVENT_TYPE)[keyof typeof EVENT_TYPE];

export const ACK_ACTION = {
	RADIO_CALL: "radio_call",
	STOP_TRUCK: "stop_truck",
	OPERATOR_SWAP: "operator_swap",
	FALSE_ALARM: "false_alarm",
} as const;
export type TAckAction = (typeof ACK_ACTION)[keyof typeof ACK_ACTION];

export const ACK_ACTIONS: TAckAction[] = [
	ACK_ACTION.RADIO_CALL,
	ACK_ACTION.STOP_TRUCK,
	ACK_ACTION.OPERATOR_SWAP,
	ACK_ACTION.FALSE_ALARM,
];

export const SHELVE_MINUTES = [30, 60, 120, 240] as const;
export type TShelveMinutes = (typeof SHELVE_MINUTES)[number];
export const DEFAULT_SHELVE_MINUTES: TShelveMinutes = 60;
export const SHELVE_REASON_MIN = 5;
export const NOTE_MAX = 500;
export const REASON_MAX = 300;

export const METRIC = {
	CLOSED_S: "closed_s",
	PERCLOS: "perclos",
	OFF_ROAD_S: "off_road_s",
	PITCH_REL: "pitch_rel",
	SPEED_KMH: "speed_kmh",
	PEAK_KMH: "peak_kmh",
	LIMIT_KMH: "limit_kmh",
	PEAK_G: "peak_g",
	STOPPED_S: "stopped_s",
	FACE_MISSING_S: "face_missing_s",
	SLOW_BLINKS: "slow_blinks",
	YAWNS: "yawns",
	PHONE_S: "phone_s",
	PHONE_SHARE: "phone_share",
	PEAK_CLOSED_S: "peak_closed_s",
	PEAK_PITCH_DROP: "peak_pitch_drop_deg",
	PEAK_OFF_ROAD_S: "peak_off_road_s",
	PEAK_PERCLOS: "peak_perclos",
	PEAK_PHONE_S: "peak_phone_s",
} as const;
export type TMetric = (typeof METRIC)[keyof typeof METRIC];
