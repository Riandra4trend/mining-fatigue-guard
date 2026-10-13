import { A, D } from "@mobily/ts-belt";
import { STATUS_TONE, type TStatusTone } from "#/shared/severity";
import { isBlinking } from "../alerts/queue";
import type { TAlert, TPoint, TSite, TTruck } from "../api/types";
import { stateTone } from "../status";
import { LABEL_SIZE, placeLabels, type TBox, type TLabelPlacement } from "./labels";
import { centroid, type TViewBox, toSvg } from "./projection";

export type TTruckMarker = {
	truckId: string;
	at: TPoint;
	tone: TStatusTone;
	blinking: boolean;
	heading: number;
	truck: TTruck;
	label: TLabelPlacement;
};

export type TZoneLabel = {
	id: string;
	name: string;
	at: TPoint;
	limit: number | null;
	noStop: boolean;
};

const LABEL_PRIORITY: Record<TStatusTone, number> = {
	[STATUS_TONE.CRITICAL]: 0,
	[STATUS_TONE.WARNING]: 1,
	[STATUS_TONE.INFO]: 2,
	[STATUS_TONE.NORMAL]: 3,
	[STATUS_TONE.UNKNOWN]: 4,
};

type TPlacedTruck = Omit<TTruckMarker, "label">;

const ZONE_TEXT = {
	FONT: 28,
	ASCENT: 27,
	DESCENT: 1,
	SIGN_HALF_WIDTH: 22,
	SIGN_BOTTOM: 36,
} as const;

export const zoneBoxes = (zones: TZoneLabel[]): TBox[] => [
	...A.map(zones, (zone) => {
		const half = Math.max(
			(zone.name.length * ZONE_TEXT.FONT * LABEL_SIZE.CHAR_WIDTH) / 2,
			ZONE_TEXT.SIGN_HALF_WIDTH,
		);
		const bottom = zone.limit === null ? ZONE_TEXT.DESCENT : ZONE_TEXT.SIGN_BOTTOM;
		return {
			x0: zone.at[0] - half,
			y0: zone.at[1] - ZONE_TEXT.ASCENT,
			x1: zone.at[0] + half,
			y1: zone.at[1] + bottom,
		};
	}),
];

const byPriority = (left: TPlacedTruck, right: TPlacedTruck): number =>
	LABEL_PRIORITY[left.tone] - LABEL_PRIORITY[right.tone] || left.at[0] - right.at[0];

export const truckMarkers = (
	trucks: TTruck[],
	alerts: TAlert[],
	box: TViewBox,
	zones: TZoneLabel[] = [],
): TTruckMarker[] => {
	const blinking = new Set(A.map(A.filter(alerts, isBlinking), (alert) => alert.truck_id));
	const located = A.filter(trucks, (truck) => truck.x !== null && truck.y !== null);
	const placed = A.sort(
		A.map(located, (truck) => ({
			truckId: truck.truck_id,
			at: toSvg([truck.x ?? 0, truck.y ?? 0], box),
			tone: stateTone(truck.state),
			blinking: blinking.has(truck.truck_id),
			heading: truck.heading_deg ?? 0,
			truck,
		})),
		byPriority,
	);
	const labels = placeLabels(
		[...A.map(placed, (marker) => ({ id: marker.truckId, at: marker.at, text: marker.truckId }))],
		zoneBoxes(zones),
	);
	const byId = A.reduce(labels, {} as Record<string, TLabelPlacement>, (acc, label) =>
		D.set(acc, label.id, label),
	);
	return [
		...A.filterMap(placed, (marker) => {
			const label = byId[marker.truckId];
			return label === undefined ? undefined : { ...marker, label };
		}),
	];
};

export const zoneLabels = (site: TSite, box: TViewBox): TZoneLabel[] => [
	...A.map(site.zones, (zone) => ({
		id: zone.id,
		name: zone.name,
		at: toSvg(zone.label_at ?? centroid(zone.polygon), box),
		limit: zone.speed_limit_kmh,
		noStop: zone.no_stop,
	})),
];

export const zoneNames = (site: TSite | undefined): Record<string, string> =>
	site === undefined
		? {}
		: A.reduce(site.zones, {} as Record<string, string>, (acc, zone) =>
				D.set(acc, zone.id, zone.name),
			);
