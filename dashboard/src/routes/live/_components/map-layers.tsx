import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import type { TSite } from "#/lib/api/types";
import type { TZoneLabel } from "#/lib/map/markers";
import { pointsAttribute, type TViewBox, toSvg } from "#/lib/map/projection";
import { cx } from "#/lib/ui/classes";
import { GLOBAL_CLASS } from "#/shared/app";
import { MAP_ID, MAP_SIZE } from "./map-constants";
import styles from "./pit-map.module.css";

type TMapLayersProps = { site: TSite; box: TViewBox; labels: TZoneLabel[] };

export const MapLayers: FC<TMapLayersProps> = (props): ReactElement => (
	<g>
		<defs>
			<pattern
				id={MAP_ID.HATCH}
				width={MAP_SIZE.HATCH}
				height={MAP_SIZE.HATCH}
				patternUnits="userSpaceOnUse"
				patternTransform="rotate(45)"
			>
				<line x1="0" y1="0" x2="0" y2={MAP_SIZE.HATCH} className={styles.hatch} />
			</pattern>
		</defs>
		<polygon points={pointsAttribute(props.site.pit_outline, props.box)} className={styles.pit} />
		{A.map(props.site.zones, (zone) => (
			<polygon
				key={zone.id}
				points={pointsAttribute(zone.polygon, props.box)}
				className={zone.no_stop ? styles.noStop : styles.zone}
			/>
		))}
		{A.map(props.site.roads, (road) => (
			<polyline
				key={road.id}
				points={pointsAttribute(road.points, props.box)}
				className={styles.road}
			/>
		))}
		{A.map(props.site.labels, (label) => {
			const [x, y] = toSvg(label.at, props.box);
			return (
				<text key={label.text} x={x} y={y} className={styles.siteLabel}>
					{label.text}
				</text>
			);
		})}
		{A.map(props.labels, (label) => (
			<g key={label.id} transform={`translate(${label.at[0]} ${label.at[1]})`}>
				<text className={styles.zoneLabel} textAnchor="middle" y={-6}>
					{label.name}
				</text>
				{label.limit !== null ? (
					<g transform="translate(0 22)">
						<rect x={-22} y={-14} width={44} height={28} rx={6} className={styles.limitBox} />
						<text className={cx(styles.limitText, GLOBAL_CLASS.NUM)} textAnchor="middle" y={8}>
							{label.limit}
						</text>
					</g>
				) : null}
			</g>
		))}
	</g>
);
