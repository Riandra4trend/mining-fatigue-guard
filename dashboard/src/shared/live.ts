export const LIVE_TYPE = {
	AUTH: "auth",
	READY: "ready",
	PING: "ping",
	ALERT: "alert.upserted",
	TRUCK: "truck.updated",
	EVENT: "event.recorded",
	CONFIG: "config.updated",
	SHELF: "shelf.updated",
	ERROR: "error",
} as const;
export type TLiveType = (typeof LIVE_TYPE)[keyof typeof LIVE_TYPE];

export const LIVE_STATUS = {
	CONNECTING: "connecting",
	LIVE: "live",
	RECONNECTING: "reconnecting",
} as const;
export type TLiveStatus = (typeof LIVE_STATUS)[keyof typeof LIVE_STATUS];

export const LIVE_CLOSE_UNAUTHENTICATED = 4401;
