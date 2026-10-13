import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { formatSpeed } from "#/lib/format/number";
import type { TTruckMarker } from "#/lib/map/markers";
import { cx } from "#/lib/ui/classes";
import { FLEET_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import { STATUS_TONE, type TStatusTone } from "#/shared/severity";
import { MAP_SIZE } from "./map-constants";
import styles from "./pit-map.module.css";

const S = MAP_SIZE.MARKER;

const markerShape = (tone: TStatusTone): ReactElement =>
	match(tone)
		.with(STATUS_TONE.CRITICAL, () => (
			<path d={`M0 ${-S - 3} ${S + 3} 0 0 ${S + 3} ${-S - 3} 0Z`} />
		))
		.with(STATUS_TONE.WARNING, () => (
			<path d={`M0 ${-S - 2} ${S + 2} ${S - 2} ${-S - 2} ${S - 2}Z`} />
		))
		.with(STATUS_TONE.NORMAL, () => <circle r={S - 4} />)
		.with(STATUS_TONE.INFO, () => (
			<rect x={-S + 4} y={-S + 4} width={2 * S - 8} height={2 * S - 8} rx={4} />
		))
		.with(STATUS_TONE.UNKNOWN, () => <circle r={S - 4} className={styles.unknownShape} />)
		.exhaustive();

type TMapTrucksProps = { markers: TTruckMarker[]; selected: string | null };

type TMarkerProps = { marker: TTruckMarker; selected: boolean };

const TruckMarker: FC<TMarkerProps> = (props): ReactElement => {
	const marker = props.marker;
	return (
		<g className={cx(styles.truck, styles[marker.tone], props.selected && styles.selected)}>
			<title>
				{FLEET_MESSAGE.markerLabel(
					marker.truckId,
					FLEET_MESSAGE.STATE[marker.truck.state],
					formatSpeed(marker.truck.speed_kmh),
				)}
			</title>
			<g transform={`translate(${marker.at[0]} ${marker.at[1]})`}>
				{props.selected ? <circle r={S + 12} className={styles.ring} /> : null}
				<g className={marker.blinking ? GLOBAL_CLASS.BLINK : undefined}>
					{markerShape(marker.tone)}
				</g>
			</g>
			<text
				x={marker.label.x}
				y={marker.label.y}
				textAnchor={marker.label.anchor}
				className={styles.truckLabel}
			>
				{marker.truckId}
			</text>
		</g>
	);
};

export const MapTrucks: FC<TMapTrucksProps> = (props): ReactElement => (
	<g>
		{A.map(props.markers, (marker) => (
			<TruckMarker
				key={marker.truckId}
				marker={marker}
				selected={marker.truckId === props.selected}
			/>
		))}
	</g>
);
