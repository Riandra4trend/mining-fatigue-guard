import type { TCalibration, TConnectivity, TOperatorState } from "#/shared/fleet";
import type { TSeverity } from "#/shared/severity";

export type TPoint = [number, number];

export type TTruck = {
	truck_id: string;
	model: string;
	device_id: string | null;
	operator_id: string | null;
	operator_name: string | null;
	connectivity: TConnectivity;
	state: TOperatorState;
	calibration: TCalibration | null;
	face_visible: boolean | null;
	last_heartbeat_at: string | null;
	heartbeat_age_s: number | null;
	x: number | null;
	y: number | null;
	speed_kmh: number | null;
	heading_deg: number | null;
	zone_id: string | null;
	perclos: number | null;
	outbox_depth: number | null;
	oldest_pending_s: number | null;
	config_version: number | null;
	agent_version: string | null;
	open_alerts: number;
	shelved_alerts: number;
	top_severity: TSeverity | null;
};

export type TZone = {
	id: string;
	name: string;
	kind: string;
	polygon: TPoint[];
	speed_limit_kmh: number | null;
	no_stop: boolean;
	label_at?: TPoint | null;
};

export type TSite = {
	id: string;
	name: string;
	bounds: [TPoint, TPoint];
	zones: TZone[];
	roads: { id: string; name: string; points: TPoint[] }[];
	labels: { text: string; at: TPoint }[];
	pit_outline: TPoint[];
};

export type TSession = {
	supervisor_id: string;
	display_name: string;
	site_name: string;
	version: string;
};

export type THealth = {
	status: string;
	service: string;
	version: string;
	database: string;
	dashboards_connected: number;
};
