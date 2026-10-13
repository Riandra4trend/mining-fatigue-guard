import { A, D } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match, P } from "ts-pattern";
import { EmptyState, ErrorState, Skeleton } from "#/components/feedback";
import { Panel } from "#/components/panel";
import type { TShiftReport } from "#/lib/api/types";
import { formatPercent, formatSeconds } from "#/lib/format/number";
import { ALERT_MESSAGE, APP_MESSAGE, REPORT_MESSAGE } from "#/messages";
import { ACK_ACTIONS, ALERT_STATE } from "#/shared/alerts";
import { GLOBAL_CLASS } from "#/shared/app";
import { SHIFT, type TShift } from "#/shared/fleet";
import pages from "../../_components/pages.module.css";
import { type TShiftReportState, useShiftReport } from "../_hooks/use-shift-report";
import { HourChart } from "./hour-chart";
import { OperatorTable } from "./operator-table";
import styles from "./report.module.css";

const SHIFTS: TShift[] = [SHIFT.NIGHT, SHIFT.DAY];

type TKpiProps = { label: string; value: string; hint?: string };

const Kpi: FC<TKpiProps> = (props): ReactElement => (
	<div className={pages.kpi}>
		<p className={pages.kpiLabel}>{props.label}</p>
		<p className={pages.kpiValue}>{props.value}</p>
		{props.hint ? <p className={pages.kpiHint}>{props.hint}</p> : null}
	</div>
);

type TControlsProps = { state: TShiftReportState };

const Controls: FC<TControlsProps> = (props): ReactElement => (
	<div className={styles.controls}>
		<label className={styles.control}>
			<span>{REPORT_MESSAGE.SHIFT_LABEL}</span>
			<select
				value={props.state.choice.shift}
				onChange={(event): void => props.state.setShift(event.target.value as TShift)}
			>
				{A.map(SHIFTS, (shift) => (
					<option key={shift} value={shift}>
						{APP_MESSAGE.SHIFT[shift]}
					</option>
				))}
			</select>
		</label>
		<label className={styles.control}>
			<span>{REPORT_MESSAGE.DATE_LABEL}</span>
			<input
				type="date"
				value={props.state.choice.day}
				onChange={(event): void => props.state.setDay(event.target.value)}
			/>
		</label>
	</div>
);

type TReportBodyProps = { report: TShiftReport };

const ReportBody: FC<TReportBodyProps> = (props): ReactElement => {
	const ack = props.report.acknowledgements;
	return (
		<>
			<div className={pages.kpis}>
				<Kpi label={REPORT_MESSAGE.KPI_ALERTS} value={String(props.report.alerts)} />
				<Kpi label={REPORT_MESSAGE.KPI_CRITICAL} value={String(props.report.critical)} />
				<Kpi label={REPORT_MESSAGE.KPI_RECORDS} value={String(props.report.records)} />
				<Kpi label={REPORT_MESSAGE.KPI_MEDIAN_ACK} value={formatSeconds(ack.median_s, 0)} />
				<Kpi label={REPORT_MESSAGE.KPI_FAST_ACK} value={formatPercent(ack.within_60s_share)} />
				<Kpi
					label={REPORT_MESSAGE.KPI_FLOOD}
					value={String(props.report.peak_alerts_10min)}
					hint={REPORT_MESSAGE.KPI_FLOOD_HINT}
				/>
			</div>
			<div className={styles.columns}>
				<Panel title={REPORT_MESSAGE.CHART_TITLE}>
					{props.report.alerts + props.report.records === 0 ? (
						<EmptyState title={REPORT_MESSAGE.NO_DATA} />
					) : (
						<HourChart buckets={props.report.by_hour} currentHour={props.report.current_hour} />
					)}
				</Panel>
				<Panel title={REPORT_MESSAGE.ACTIONS_TITLE}>
					<dl className={styles.actions}>
						{A.map(ACK_ACTIONS, (action) => (
							<div key={action}>
								<dt>{ALERT_MESSAGE.ACTION[action]}</dt>
								<dd className={GLOBAL_CLASS.NUM}>{D.get(ack.by_action, action) ?? 0}</dd>
							</div>
						))}
						<div>
							<dt>{REPORT_MESSAGE.ACTIONS_SHELVED}</dt>
							<dd className={GLOBAL_CLASS.NUM}>{props.report.shelves}</dd>
						</div>
						<div>
							<dt>{ALERT_MESSAGE.STATE[ALERT_STATE.ACTIVE_UNACKNOWLEDGED]}</dt>
							<dd className={GLOBAL_CLASS.NUM}>{ack.awaiting}</dd>
						</div>
					</dl>
				</Panel>
			</div>
			<Panel title={REPORT_MESSAGE.OPERATORS_TITLE} bodyClassName={pages.scroll}>
				{A.isEmpty(props.report.operators) ? (
					<EmptyState title={REPORT_MESSAGE.NO_OPERATORS} />
				) : (
					<OperatorTable rows={props.report.operators} />
				)}
			</Panel>
		</>
	);
};

export const ReportPage: FC = (): ReactElement => {
	const state = useShiftReport();
	const report = state.report.data;
	return (
		<div className={pages.page}>
			<div className={pages.heading}>
				<div>
					<h1 className={pages.title}>{REPORT_MESSAGE.TITLE}</h1>
					<p className={pages.subtitle}>{REPORT_MESSAGE.SUBTITLE}</p>
				</div>
				<Controls state={state} />
			</div>
			{match({ report, failed: state.report.isError })
				.with({ report: P.nonNullable }, (value) => <ReportBody report={value.report} />)
				.with({ failed: true }, () => <ErrorState error={state.report.error} />)
				.otherwise(() => (
					<Skeleton rows={3} height={120} />
				))}
		</div>
	);
};
