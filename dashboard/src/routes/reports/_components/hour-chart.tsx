import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { StatusShape } from "#/components/status-shape";
import type { THourBucket } from "#/lib/api/types";
import { formatShortClock } from "#/lib/format/time";
import { columns, niceMax, PLOT, segmentPath, ticks, yOf } from "#/lib/report/chart";
import { severityTone } from "#/lib/status";
import { cx } from "#/lib/ui/classes";
import { REPORT_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import { SEVERITY } from "#/shared/severity";
import { useActiveHour } from "../_hooks/use-active-hour";
import styles from "./report.module.css";

type THourChartProps = { buckets: THourBucket[]; currentHour: number | null };

export const HourChart: FC<THourChartProps> = (props): ReactElement => {
	const hover = useActiveHour();
	const max = niceMax(
		A.reduce(props.buckets, 0, (best, b) => Math.max(best, b.critical + b.warning + b.info)),
	);
	const cols = columns(props.buckets, max);
	const hovered =
		hover.active === null
			? null
			: (A.find(cols, (column) => column.bucket.hour === hover.active) ?? null);
	return (
		<figure className={styles.chartFigure}>
			<ul className={styles.legend}>
				<li>
					<StatusShape tone={severityTone(SEVERITY.CRITICAL)} size={11} />
					{REPORT_MESSAGE.CHART_CRITICAL}
				</li>
				<li>
					<StatusShape tone={severityTone(SEVERITY.WARNING)} size={11} />
					{REPORT_MESSAGE.CHART_WARNING}
				</li>
				<li>
					<StatusShape tone={severityTone(SEVERITY.INFO)} size={11} />
					{REPORT_MESSAGE.CHART_INFO}
				</li>
			</ul>
			<svg className={styles.chart} viewBox={`0 0 ${PLOT.WIDTH} ${PLOT.HEIGHT}`} aria-hidden="true">
				{A.map(ticks(max), (tick) => (
					<g key={tick}>
						<line
							x1={PLOT.LEFT}
							x2={PLOT.RIGHT}
							y1={yOf(tick, max)}
							y2={yOf(tick, max)}
							className={styles.grid}
						/>
						<text
							x={PLOT.LEFT - 8}
							y={yOf(tick, max) + 4}
							className={cx(styles.tick, GLOBAL_CLASS.NUM)}
							textAnchor="end"
						>
							{tick}
						</text>
					</g>
				))}
				{A.map(cols, (column) => (
					<g
						key={column.bucket.hour}
						className={styles.column}
						onPointerEnter={(): void => hover.enter(column.bucket.hour)}
						onPointerLeave={hover.leave}
					>
						<rect
							x={column.x - 26}
							y={PLOT.TOP}
							width={52}
							height={PLOT.BOTTOM - PLOT.TOP}
							className={styles.hit}
						/>
						{A.map(column.segments, (segment) => (
							<path
								key={segment.severity}
								d={segmentPath(column.x, segment)}
								className={styles[segment.severity]}
							/>
						))}
						<text
							x={column.x}
							y={PLOT.BOTTOM + 18}
							className={cx(styles.tick, GLOBAL_CLASS.NUM)}
							textAnchor="middle"
						>
							{REPORT_MESSAGE.hour(column.bucket.hour)}
						</text>
						<text
							x={column.x}
							y={PLOT.BOTTOM + 34}
							className={cx(styles.subtick, GLOBAL_CLASS.NUM)}
							textAnchor="middle"
						>
							{formatShortClock(column.bucket.starts_at)}
						</text>
						{column.bucket.hour === props.currentHour ? (
							<text x={column.x} y={PLOT.TOP - 8} className={styles.now} textAnchor="middle">
								{REPORT_MESSAGE.CHART_NOW}
							</text>
						) : null}
					</g>
				))}
				<line
					x1={PLOT.LEFT}
					x2={PLOT.RIGHT}
					y1={PLOT.BOTTOM}
					y2={PLOT.BOTTOM}
					className={styles.axis}
				/>
			</svg>
			{hovered ? (
				<div
					className={cx(styles.tooltip, GLOBAL_CLASS.NUM)}
					style={{ left: `${(hovered.x / PLOT.WIDTH) * 100}%` }}
				>
					<p className={styles.tooltipTitle}>
						{REPORT_MESSAGE.hourLabel(
							hovered.bucket.hour,
							formatShortClock(hovered.bucket.starts_at),
						)}
					</p>
					<p>
						<strong>{hovered.bucket.critical}</strong> {REPORT_MESSAGE.CHART_CRITICAL}
					</p>
					<p>
						<strong>{hovered.bucket.warning}</strong> {REPORT_MESSAGE.CHART_WARNING}
					</p>
					<p>
						<strong>{hovered.bucket.info}</strong> {REPORT_MESSAGE.CHART_INFO}
					</p>
				</div>
			) : null}
			<table className={GLOBAL_CLASS.HIDDEN}>
				<caption>{REPORT_MESSAGE.CHART_LABEL}</caption>
				<tbody>
					{A.map(props.buckets, (bucket) => (
						<tr key={bucket.hour}>
							<td>
								{REPORT_MESSAGE.bucketLabel(
									bucket.hour,
									bucket.critical,
									bucket.warning,
									bucket.info,
								)}
							</td>
						</tr>
					))}
				</tbody>
			</table>
		</figure>
	);
};
