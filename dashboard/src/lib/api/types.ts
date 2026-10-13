import type { TAckAction, TAlertState, TEventKind, TEventType } from "#/shared/alerts";
import type { TSeverity } from "#/shared/severity";

import type { TPoint } from "./fleet-types";

export type { TPoint };
export type TMetrics = Record<string, number>;

export type TAlert = {
	id: number;
	truck_id: string;
	operator_id: string | null;
	operator_name: string | null;
	kind: TEventKind;
	severity: TSeverity;
	state: TAlertState;
	requires_ack: boolean;
	causes: TEventKind[];
	opened_at: string;
	last_event_at: string;
	cleared_at: string | null;
	occurrences: number;
	late: boolean;
	delay_s: number;
	zone_id: string | null;
	x: number | null;
	y: number | null;
	speed_kmh: number | null;
	metrics: TMetrics;
	acknowledged_at: string | null;
	acknowledged_by: string | null;
	ack_action: TAckAction | null;
	ack_note: string | null;
	realarmed: boolean;
	shelvable: boolean;
	shelved_until: string | null;
};

export type TSignalTrace = {
	hz: number;
	start_offset_s: number;
	offsets_s?: number[];
	closure: (number | null)[];
	pitch_deg: (number | null)[];
	yaw_deg: (number | null)[];
};

export type TEvent = {
	id: number;
	truck_id: string;
	operator_id: string | null;
	type: TEventType;
	kind: TEventKind;
	severity: TSeverity;
	episode_id: string | null;
	occurrences: number;
	occurred_at: string;
	received_at: string;
	late: boolean;
	zone_id: string | null;
	x: number | null;
	y: number | null;
	speed_kmh: number | null;
	metrics: TMetrics;
	has_snapshot: boolean;
};

export type TAcknowledgement = {
	supervisor_name: string;
	action: TAckAction;
	note: string | null;
	at: string;
	severity: TSeverity;
	occurrences: number;
};

export type TAlertDetail = TAlert & {
	trace: TSignalTrace | null;
	events: TEvent[];
	acknowledgements: TAcknowledgement[];
	snapshot: { jpeg_base64: string; blurred: boolean } | null;
};

export type TShelf = {
	id: number;
	truck_id: string;
	kind: TEventKind;
	reason: string;
	shelved_by: string;
	shelved_at: string;
	until: string;
	ended_at: string | null;
	ended_by: string | null;
	active: boolean;
	hidden_alerts: number;
};

export type TAckInput = { action: TAckAction; note: string | null };
export type TAckRequest = { id: number; body: TAckInput };
export type TShelveInput = { minutes: number; reason: string };
export type TShelveRequest = { id: number; body: TShelveInput };

export * from "./fleet-types";
export * from "./report-types";
