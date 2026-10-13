export const API_PATH = {
	SESSION: "/api/v1/session",
	ALERTS: "/api/v1/alerts",
	TRUCKS: "/api/v1/trucks",
	SITE: "/api/v1/site",
	EVENTS: "/api/v1/events",
	REPORT: "/api/v1/reports/shift",
	CONFIG: "/api/v1/config",
	SHELVES: "/api/v1/shelves",
	LIVE: "/api/v1/ws",
	HEALTH: "/api/v1/health",
} as const;

export const alertPath = (alertId: number): string => `${API_PATH.ALERTS}/${alertId}`;
export const acknowledgePath = (alertId: number): string => `${alertPath(alertId)}/acknowledge`;
export const shelvePath = (alertId: number): string => `${alertPath(alertId)}/shelve`;
export const unshelvePath = (shelfId: number): string => `${API_PATH.SHELVES}/${shelfId}/unshelve`;

export const ALERT_SCOPE = {
	OPEN: "open",
	SHELVED: "shelved",
	RECENT: "recent",
} as const;
export type TAlertScope = (typeof ALERT_SCOPE)[keyof typeof ALERT_SCOPE];

export const QUERY_KEY = {
	SESSION: ["session"],
	ALERTS_OPEN: ["alerts", ALERT_SCOPE.OPEN],
	ALERTS_SHELVED: ["alerts", ALERT_SCOPE.SHELVED],
	ALERTS_RECENT: ["alerts", ALERT_SCOPE.RECENT],
	ALERT: ["alert"],
	SHELVES: ["shelves"],
	TRUCKS: ["trucks"],
	SITE: ["site"],
	EVENTS: ["events"],
	REPORT: ["report"],
	CONFIG: ["config"],
	HEALTH: ["health"],
} as const;

export const HEADER = {
	AUTHORIZATION: "Authorization",
	CONTENT_TYPE: "Content-Type",
	REQUEST_ID: "X-Request-ID",
} as const;

export const BEARER = "Bearer";
export const JSON_TYPE = "application/json";
export const HTTP_METHOD = { GET: "GET", POST: "POST", PUT: "PUT" } as const;

export const API_ERROR_CODE = {
	NETWORK: "network_error",
	INVALID_RESPONSE: "invalid_response",
	UNAUTHENTICATED: "unauthenticated",
	VALIDATION: "validation_error",
	NOT_FOUND: "not_found",
	ALREADY_ACKNOWLEDGED: "already_acknowledged",
	NOT_ACKNOWLEDGEABLE: "not_acknowledgeable",
	NOT_SHELVABLE: "not_shelvable",
	ALREADY_SHELVED: "already_shelved",
	SHELF_ENDED: "shelf_ended",
	INTERNAL: "internal_error",
} as const;
export type TApiErrorCode = (typeof API_ERROR_CODE)[keyof typeof API_ERROR_CODE];
