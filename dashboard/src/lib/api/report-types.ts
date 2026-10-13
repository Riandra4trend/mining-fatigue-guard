import type { TShift, TSnapshotPolicy } from "#/shared/fleet";

export type THourBucket = {
	hour: number;
	starts_at: string;
	critical: number;
	warning: number;
	info: number;
};

export type TOperatorRow = {
	operator_id: string;
	operator_name: string | null;
	trucks: string[];
	alerts: number;
	critical: number;
	microsleeps: number;
	eyes_off_road: number;
	phone_use: number;
	fatigue_cautions: number;
	overspeed: number;
	harsh_events: number;
	peak_hour: number | null;
};

export type TShiftReport = {
	shift: TShift;
	day: string;
	start: string;
	end: string;
	timezone: string;
	current_hour: number | null;
	alerts: number;
	critical: number;
	warning: number;
	records: number;
	by_hour: THourBucket[];
	by_kind: Record<string, number>;
	operators: TOperatorRow[];
	acknowledgements: {
		acknowledged: number;
		awaiting: number;
		median_s: number | null;
		p90_s: number | null;
		within_60s_share: number | null;
		by_action: Record<string, number>;
	};
	peak_alerts_10min: number;
	flood_windows: number;
	shelves: number;
};

export type TThresholdGroup = Record<string, number>;

export type TConfigDocument = {
	fatigue: TThresholdGroup;
	alarm: TThresholdGroup;
	compliance: TThresholdGroup;
	snapshot_policy: TSnapshotPolicy;
};

export type TConfig = {
	version: number;
	created_at: string;
	created_by: string;
	document: TConfigDocument;
	trucks_on_version: number;
	trucks_reporting: number;
};
