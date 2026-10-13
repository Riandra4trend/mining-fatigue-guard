import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { StatusBadge } from "#/components/status-badge";
import type { TTruck } from "#/lib/api/types";
import { truckZone } from "#/lib/fleet/where";
import { formatPercent, formatSpeed } from "#/lib/format/number";
import { formatDuration } from "#/lib/format/time";
import { linkTone, severityTone, stateTone } from "#/lib/status";
import { cx } from "#/lib/ui/classes";
import { ALERT_MESSAGE, FLEET_MESSAGE, FORMAT_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import styles from "../../_components/pages.module.css";

type TFleetTableProps = {
	trucks: TTruck[];
	zoneNames: Record<string, string>;
	configVersion: number | undefined;
};

export const FleetTable: FC<TFleetTableProps> = (props): ReactElement => (
	<table className={cx(styles.table, styles.compact)}>
		<thead>
			<tr>
				<th scope="col">{FLEET_MESSAGE.COLUMN_TRUCK}</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_OPERATOR}</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_STATE}</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_ALERTS}</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_LINK}</th>
				<th scope="col" className={styles.right}>
					{FLEET_MESSAGE.COLUMN_HEARTBEAT}
				</th>
				<th scope="col" className={styles.right}>
					{FLEET_MESSAGE.COLUMN_SPEED}
				</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_ZONE}</th>
				<th scope="col" className={styles.right}>
					{FLEET_MESSAGE.COLUMN_PERCLOS}
				</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_CALIBRATION}</th>
				<th scope="col" className={styles.right}>
					{FLEET_MESSAGE.COLUMN_OUTBOX}
				</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_CONFIG}</th>
				<th scope="col">{FLEET_MESSAGE.COLUMN_AGENT}</th>
			</tr>
		</thead>
		<tbody>
			{A.map(props.trucks, (truck) => (
				<tr key={truck.truck_id}>
					<th scope="row" className={styles.strong}>
						{truck.truck_id}
						<div className={styles.muted}>{truck.model}</div>
					</th>
					<td>{truck.operator_name ?? FLEET_MESSAGE.NO_OPERATOR}</td>
					<td>
						<StatusBadge tone={stateTone(truck.state)} label={FLEET_MESSAGE.STATE[truck.state]} />
					</td>
					<td>
						{truck.top_severity ? (
							<StatusBadge
								tone={severityTone(truck.top_severity)}
								label={`${truck.open_alerts} ${ALERT_MESSAGE.SEVERITY[truck.top_severity]}`}
							/>
						) : (
							<span className={styles.muted}>{FORMAT_MESSAGE.NOT_SET}</span>
						)}
						{truck.shelved_alerts > 0 ? (
							<div className={styles.muted}>{FLEET_MESSAGE.shelved(truck.shelved_alerts)}</div>
						) : null}
					</td>
					<td>
						<StatusBadge
							tone={linkTone(truck.connectivity)}
							label={FLEET_MESSAGE.CONNECTIVITY[truck.connectivity]}
						/>
					</td>
					<td className={cx(styles.right, GLOBAL_CLASS.NUM)}>
						{formatDuration(truck.heartbeat_age_s)}
					</td>
					<td className={cx(styles.right, GLOBAL_CLASS.NUM)}>{formatSpeed(truck.speed_kmh)}</td>
					<td>{truckZone(truck, props.zoneNames)}</td>
					<td className={cx(styles.right, GLOBAL_CLASS.NUM)}>{formatPercent(truck.perclos)}</td>
					<td>
						{truck.calibration
							? FLEET_MESSAGE.CALIBRATION[truck.calibration]
							: FORMAT_MESSAGE.NOT_SET}
					</td>
					<td className={cx(styles.right, GLOBAL_CLASS.NUM)}>
						{truck.outbox_depth === null
							? FORMAT_MESSAGE.NOT_SET
							: FLEET_MESSAGE.pending(truck.outbox_depth)}
					</td>
					<td className={GLOBAL_CLASS.NUM}>
						{truck.config_version === null
							? FORMAT_MESSAGE.NOT_SET
							: FLEET_MESSAGE.version(truck.config_version)}
						{truck.config_version !== null &&
						props.configVersion !== undefined &&
						truck.config_version !== props.configVersion ? (
							<span className={styles.muted}> {FLEET_MESSAGE.OUTDATED}</span>
						) : null}
					</td>
					<td className={GLOBAL_CLASS.NUM}>{truck.agent_version ?? FORMAT_MESSAGE.NOT_SET}</td>
				</tr>
			))}
		</tbody>
	</table>
);
