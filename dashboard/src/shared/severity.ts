export const SEVERITY = {
	CRITICAL: "critical",
	WARNING: "warning",
	INFO: "info",
} as const;
export type TSeverity = (typeof SEVERITY)[keyof typeof SEVERITY];

export const SEVERITY_RANK = {
	[SEVERITY.CRITICAL]: 3,
	[SEVERITY.WARNING]: 2,
	[SEVERITY.INFO]: 1,
} as const;

export const STATUS_TONE = {
	CRITICAL: "critical",
	WARNING: "warning",
	NORMAL: "normal",
	INFO: "info",
	UNKNOWN: "unknown",
} as const;
export type TStatusTone = (typeof STATUS_TONE)[keyof typeof STATUS_TONE];
