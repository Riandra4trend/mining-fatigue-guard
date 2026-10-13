import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { Skeleton } from "#/components/feedback";
import { Panel } from "#/components/panel";
import { StatusBadge } from "#/components/status-badge";
import type { TTruck } from "#/lib/api/types";
import { truckZone } from "#/lib/fleet/where";
import { formatPercent, formatSpeed } from "#/lib/format/number";
import { formatDuration } from "#/lib/format/time";
import { linkTone, stateTone } from "#/lib/status";
import { cx } from "#/lib/ui/classes";
import { FLEET_MESSAGE, LIVE_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import styles from "./live.module.css";

type TTruckListProps = {
	trucks: TTruck[] | undefined;
	zoneNames: Record<string, string>;
	selected: string | null;
	onSelect: (truckId: string) => void;
	className?: string;
};

export const TruckList: FC<TTruckListProps> = (props): ReactElement => (
	<Panel title={LIVE_MESSAGE.TRUCKS_TITLE} className={props.className}>
		{props.trucks === undefined ? (
			<Skeleton rows={5} height={34} />
		) : (
			<table className={styles.trucks}>
				<thead>
					<tr>
						<th scope="col">{FLEET_MESSAGE.COLUMN_TRUCK}</th>
						<th scope="col">{FLEET_MESSAGE.COLUMN_OPERATOR}</th>
						<th scope="col">{FLEET_MESSAGE.COLUMN_STATE}</th>
						<th scope="col" className={styles.right}>
							{FLEET_MESSAGE.COLUMN_SPEED}
						</th>
						<th scope="col">{FLEET_MESSAGE.COLUMN_ZONE}</th>
						<th scope="col" className={styles.right}>
							{FLEET_MESSAGE.COLUMN_PERCLOS}
						</th>
						<th scope="col">{FLEET_MESSAGE.COLUMN_LINK}</th>
					</tr>
				</thead>
				<tbody>
					{A.map(props.trucks, (truck) => (
						<tr
							key={truck.truck_id}
							className={truck.truck_id === props.selected ? styles.selectedRow : undefined}
						>
							<th scope="row">
								<button
									type="button"
									className={styles.truckButton}
									aria-pressed={truck.truck_id === props.selected}
									onClick={(): void => props.onSelect(truck.truck_id)}
								>
									{truck.truck_id}
								</button>
							</th>
							<td>{truck.operator_name ?? FLEET_MESSAGE.NO_OPERATOR}</td>
							<td>
								<StatusBadge
									tone={stateTone(truck.state)}
									label={FLEET_MESSAGE.STATE[truck.state]}
								/>
							</td>
							<td className={cx(styles.right, GLOBAL_CLASS.NUM)}>{formatSpeed(truck.speed_kmh)}</td>
							<td>{truckZone(truck, props.zoneNames)}</td>
							<td className={cx(styles.right, GLOBAL_CLASS.NUM)}>{formatPercent(truck.perclos)}</td>
							<td>
								<span className={styles.link}>
									<StatusBadge
										tone={linkTone(truck.connectivity)}
										label={FLEET_MESSAGE.CONNECTIVITY[truck.connectivity]}
									/>
									<span className={cx(styles.age, GLOBAL_CLASS.NUM)}>
										{formatDuration(truck.heartbeat_age_s)}
									</span>
								</span>
							</td>
						</tr>
					))}
				</tbody>
			</table>
		)}
	</Panel>
);
