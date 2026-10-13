export const OPERATOR_STATE = {
	CALIBRATING: "calibrating",
	NORMAL: "normal",
	CAUTION: "caution",
	ALARM: "alarm",
	UNKNOWN: "unknown",
} as const;
export type TOperatorState = (typeof OPERATOR_STATE)[keyof typeof OPERATOR_STATE];

export const CONNECTIVITY = {
	ONLINE: "online",
	DELAYED: "delayed",
	OFFLINE: "offline",
} as const;
export type TConnectivity = (typeof CONNECTIVITY)[keyof typeof CONNECTIVITY];

export const CALIBRATION = {
	PENDING: "pending",
	CALIBRATED: "calibrated",
	SUSPECT: "suspect",
} as const;
export type TCalibration = (typeof CALIBRATION)[keyof typeof CALIBRATION];

export const SHIFT = {
	DAY: "day",
	NIGHT: "night",
} as const;
export type TShift = (typeof SHIFT)[keyof typeof SHIFT];

export const SNAPSHOT_POLICY = {
	OFF: "off",
	BLURRED: "blurred",
	EVIDENCE: "evidence",
} as const;
export type TSnapshotPolicy = (typeof SNAPSHOT_POLICY)[keyof typeof SNAPSHOT_POLICY];

export const SITE_TIME_ZONE = "Asia/Jakarta";
export const ISO_DATE_LOCALE = "en-CA";
