import type { FC, ReactElement } from "react";
import { match, P } from "ts-pattern";
import { ErrorState, Skeleton } from "#/components/feedback";
import { Panel } from "#/components/panel";
import type { TAlert, TSite, TTruck } from "#/lib/api/types";
import { truckMarkers, zoneLabels } from "#/lib/map/markers";
import { viewBoxAttribute, viewBoxOf } from "#/lib/map/projection";
import { LIVE_MESSAGE } from "#/messages";
import { MAP_SIZE } from "./map-constants";
import { MapLayers } from "./map-layers";
import { MapLegend } from "./map-legend";
import { MapTrucks } from "./map-trucks";
import styles from "./pit-map.module.css";

type TPitMapProps = {
	site: TSite | undefined;
	siteError: unknown;
	trucks: TTruck[];
	alerts: TAlert[];
	selected: string | null;
	className?: string;
};

type TScaleBarProps = { height: number };

const ScaleBar: FC<TScaleBarProps> = (props): ReactElement => {
	const y = props.height - MAP_SIZE.SCALE_Y;
	const x = MAP_SIZE.SCALE_X;
	return (
		<g className={styles.scale}>
			<line x1={x} y1={y} x2={x + MAP_SIZE.SCALE_M} y2={y} />
			<line x1={x} y1={y - 8} x2={x} y2={y + 8} />
			<line x1={x + MAP_SIZE.SCALE_M} y1={y - 8} x2={x + MAP_SIZE.SCALE_M} y2={y + 8} />
			<text x={x + MAP_SIZE.SCALE_M / 2} y={y - 14} textAnchor="middle">
				{LIVE_MESSAGE.SCALE}
			</text>
			<g transform={`translate(${x + 10} ${y - 110})`}>
				<path d="M0 -36 14 8 0 0 -14 8Z" />
				<text y={36} textAnchor="middle">
					{LIVE_MESSAGE.NORTH}
				</text>
			</g>
		</g>
	);
};

type TSiteMapProps = Omit<TPitMapProps, "site" | "siteError" | "className"> & { site: TSite };

const SiteMap: FC<TSiteMapProps> = (props): ReactElement => {
	const box = viewBoxOf(props.site.bounds);
	const zones = zoneLabels(props.site, box);
	return (
		<>
			<svg
				className={styles.map}
				viewBox={viewBoxAttribute(box)}
				preserveAspectRatio="xMidYMid meet"
				role="img"
				aria-label={LIVE_MESSAGE.MAP_LABEL}
			>
				<MapLayers site={props.site} box={box} labels={zones} />
				<MapTrucks
					markers={truckMarkers(props.trucks, props.alerts, box, zones)}
					selected={props.selected}
				/>
				<ScaleBar height={box.height} />
			</svg>
			<MapLegend />
		</>
	);
};

export const PitMap: FC<TPitMapProps> = (props): ReactElement =>
	match(props.site)
		.with(P.nonNullable, (site) => (
			<Panel
				title={LIVE_MESSAGE.MAP_TITLE}
				subtitle={site.name}
				className={props.className}
				bodyClassName={styles.body}
			>
				<SiteMap
					site={site}
					trucks={props.trucks}
					alerts={props.alerts}
					selected={props.selected}
				/>
			</Panel>
		))
		.otherwise(() => (
			<Panel title={LIVE_MESSAGE.MAP_TITLE} className={props.className}>
				{props.siteError ? (
					<ErrorState error={props.siteError} />
				) : (
					<Skeleton rows={1} height={360} />
				)}
			</Panel>
		));
