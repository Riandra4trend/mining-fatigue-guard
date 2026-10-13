import { SNAPSHOT_POLICY } from "#/shared/fleet";

export const SETTINGS_MESSAGE_EN = {
	TITLE: "Thresholds",
	SUBTITLE: "Versioned configuration served to every cab agent",
	VERSION: "Version",
	SET_BY: "Set by",
	RUNNING: "Running on",
	FATIGUE: "Fatigue and distraction",
	ALARM: "Alarm timing",
	COMPLIANCE: "Driving rules",
	SNAPSHOT_POLICY: "Snapshot policy",
	SNAPSHOT: {
		[SNAPSHOT_POLICY.OFF]: "Off, no image leaves the cab",
		[SNAPSHOT_POLICY.BLURRED]: "Downscaled and face-blurred",
		[SNAPSHOT_POLICY.EVIDENCE]: "Evidence, not blurred",
	},
	NOTE: "Each cab reports the version it runs in its heartbeat. Operator baselines stay frozen for the shift whatever changes here.",
	EDIT: "Edit thresholds",
	SAVE: "Save as new version",
	SAVING: "Saving",
	CANCEL: "Cancel",
	FIELD_INVALID: "Outside the allowed range",
	GROUP_INVALID:
		"Some values in this group contradict each other, for example a clear level above its trigger level.",
	EDIT_NOTE:
		"Saving creates a new version. Cabs pick it up at their next poll, within a minute, and keep what their detectors have already seen.",
	RUNNING_HINT: "reporting cabs run this version",
	running: (onVersion: number, reporting: number): string => `${onVersion} of ${reporting}`,
	savedAs: (version: number): string => `Saved as version ${version}`,
} as const;
