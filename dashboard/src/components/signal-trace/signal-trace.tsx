import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import type { TSignalTrace } from "#/lib/api/types";
import { isClosed, never, runs } from "#/lib/charts/trace";
import { formatDegrees, formatPercent } from "#/lib/format/number";
import { cx } from "#/lib/ui/classes";
import { ALERT_MESSAGE, FORMAT_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import { FRAME, traceLayout } from "./layout";
import styles from "./signal-trace.module.css";
import { useTraceHover } from "./use-trace-hover";

type TSignalTraceProps = { trace: TSignalTrace };

const THRESHOLD = 0.8;

export const SignalTrace: FC<TSignalTraceProps> = (props): ReactElement => {
	const layout = traceLayout(props.trace);
	const hover = useTraceHover(layout);
	const point = hover.index === null ? null : (layout.points[hover.index] ?? null);
	const closureRuns = runs(layout.points, (p) => p.closure, layout.closure, isClosed);
	const pitchRuns = runs(layout.points, (p) => p.pitch, layout.pitch, never);
	const zeroPitch = layout.pitch.y(0);
	return (
		<figure className={styles.figure}>
			<svg
				className={styles.chart}
				viewBox={`0 0 ${FRAME.WIDTH} ${FRAME.HEIGHT}`}
				role="img"
				aria-label={ALERT_MESSAGE.SIGNAL_TRACE_HINT}
				onPointerMove={hover.onPointerMove}
				onPointerLeave={hover.onPointerLeave}
			>
				<text x={FRAME.LEFT} y={14} className={styles.title}>
					{ALERT_MESSAGE.CLOSURE_SERIES}
				</text>
				{A.map([0, 0.5, 1], (value) => (
					<g key={value}>
						<line
							x1={FRAME.LEFT}
							x2={FRAME.RIGHT}
							y1={layout.closure.y(value)}
							y2={layout.closure.y(value)}
							className={styles.grid}
						/>
						<text
							x={FRAME.LEFT - 6}
							y={layout.closure.y(value) + 4}
							className={cx(styles.tick, GLOBAL_CLASS.NUM)}
							textAnchor="end"
						>
							{formatPercent(value)}
						</text>
					</g>
				))}
				<line
					x1={FRAME.LEFT}
					x2={FRAME.RIGHT}
					y1={layout.closure.y(THRESHOLD)}
					y2={layout.closure.y(THRESHOLD)}
					className={styles.threshold}
				/>
				<text
					x={FRAME.RIGHT}
					y={layout.closure.y(THRESHOLD) - 5}
					className={styles.thresholdLabel}
					textAnchor="end"
				>
					{ALERT_MESSAGE.CLOSED_THRESHOLD}
				</text>
				{A.map(closureRuns, (run) => (
					<polyline
						key={run.xy[0]}
						points={run.xy.join(" ")}
						className={run.alert ? styles.alertLine : styles.line}
					/>
				))}
				<text x={FRAME.LEFT} y={FRAME.PITCH_TOP - 10} className={styles.title}>
					{ALERT_MESSAGE.PITCH_SERIES}
				</text>
				<line
					x1={FRAME.LEFT}
					x2={FRAME.RIGHT}
					y1={zeroPitch}
					y2={zeroPitch}
					className={styles.grid}
				/>
				{A.map(layout.pitchDomain, (value) => (
					<text
						key={value}
						x={FRAME.LEFT - 6}
						y={layout.pitch.y(value) + 4}
						className={cx(styles.tick, GLOBAL_CLASS.NUM)}
						textAnchor="end"
					>
						{Math.round(value)}
					</text>
				))}
				{A.map(pitchRuns, (run) => (
					<polyline key={run.xy[0]} points={run.xy.join(" ")} className={styles.line} />
				))}
				{A.map(layout.ticks, (tick) => (
					<text
						key={tick}
						x={layout.x(tick)}
						y={FRAME.AXIS_Y}
						className={cx(styles.tick, GLOBAL_CLASS.NUM)}
						textAnchor="middle"
					>
						{`${tick} ${FORMAT_MESSAGE.SECONDS}`}
					</text>
				))}
				<line
					x1={layout.x(0)}
					x2={layout.x(0)}
					y1={FRAME.CLOSURE_TOP}
					y2={FRAME.PITCH_BOTTOM}
					className={styles.event}
				/>
				{point ? (
					<line
						x1={layout.x(point.t)}
						x2={layout.x(point.t)}
						y1={FRAME.CLOSURE_TOP}
						y2={FRAME.PITCH_BOTTOM}
						className={styles.crosshair}
					/>
				) : null}
			</svg>
			{point ? (
				<div
					className={cx(styles.tooltip, GLOBAL_CLASS.NUM)}
					style={{ left: `${(layout.x(point.t) / FRAME.WIDTH) * 100}%` }}
				>
					<strong>{formatPercent(point.closure)}</strong>{" "}
					<span>{ALERT_MESSAGE.CLOSURE_SERIES}</span>
					<br />
					<strong>{formatDegrees(point.pitch)}</strong> <span>{ALERT_MESSAGE.PITCH_SERIES}</span>
					<br />
					<span>{`${point.t.toFixed(1)} ${FORMAT_MESSAGE.SECONDS}`}</span>
				</div>
			) : null}
			<figcaption className={styles.caption}>{ALERT_MESSAGE.SIGNAL_TRACE_HINT}</figcaption>
		</figure>
	);
};
