import type { FC, ReactElement } from "react";
import { match, P } from "ts-pattern";
import { ErrorState, Skeleton } from "#/components/feedback";
import { Panel } from "#/components/panel";
import { zoneNames } from "#/lib/map/markers";
import { cx } from "#/lib/ui/classes";
import { FLEET_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import styles from "../../_components/pages.module.css";
import { fleetSummary, useFleet } from "../_hooks/use-fleet";
import { FleetTable } from "./fleet-table";

type TKpiProps = { label: string; value: number };

const Kpi: FC<TKpiProps> = (props): ReactElement => (
	<div className={styles.kpi}>
		<p className={styles.kpiLabel}>{props.label}</p>
		<p className={cx(styles.kpiValue, GLOBAL_CLASS.NUM)}>{props.value}</p>
	</div>
);

export const FleetPage: FC = (): ReactElement => {
	const fleet = useFleet();
	const summary = fleetSummary(fleet.trucks.data ?? []);
	return (
		<div className={styles.page}>
			<div className={styles.heading}>
				<div>
					<h1 className={styles.title}>{FLEET_MESSAGE.TITLE}</h1>
					<p className={styles.subtitle}>{FLEET_MESSAGE.SUBTITLE}</p>
				</div>
			</div>
			<div className={styles.kpis}>
				<Kpi label={FLEET_MESSAGE.SUMMARY_ONLINE} value={summary.reporting} />
				<Kpi label={FLEET_MESSAGE.SUMMARY_ATTENTION} value={summary.attention} />
				<Kpi label={FLEET_MESSAGE.SUMMARY_BACKLOG} value={summary.backlog} />
				<Kpi label={FLEET_MESSAGE.SUMMARY_SILENT} value={summary.silent} />
			</div>
			<Panel title={FLEET_MESSAGE.TITLE} bodyClassName={styles.scroll}>
				{match(fleet.trucks)
					.with({ data: P.nonNullable }, (query) => (
						<FleetTable
							trucks={query.data}
							zoneNames={zoneNames(fleet.site.data)}
							configVersion={fleet.configVersion}
						/>
					))
					.with({ isError: true }, (query) => (
						<ErrorState error={query.error} onRetry={(): void => void query.refetch()} />
					))
					.otherwise(() => (
						<Skeleton rows={8} height={36} />
					))}
			</Panel>
		</div>
	);
};
