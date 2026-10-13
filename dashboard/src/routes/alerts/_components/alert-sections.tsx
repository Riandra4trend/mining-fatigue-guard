import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { StatusBadge } from "#/components/status-badge";
import { metricRows } from "#/lib/alerts/metrics";
import type { TAcknowledgement, TAlert, TAlertDetail, TEvent } from "#/lib/api/types";
import { formatClock } from "#/lib/format/time";
import { severityTone } from "#/lib/status";
import { cx } from "#/lib/ui/classes";
import { ALERT_MESSAGE } from "#/messages";
import { EVENT_TYPE, type TEventType } from "#/shared/alerts";
import { GLOBAL_CLASS } from "#/shared/app";
import styles from "./alert-page.module.css";

const JPEG_PREFIX = "data:image/jpeg;base64,";

const typeLabel = (type: TEventType): string =>
	match(type)
		.with(EVENT_TYPE.EPISODE_OPENED, () => ALERT_MESSAGE.EVENT_TYPE_OPENED)
		.with(EVENT_TYPE.EPISODE_UPDATED, () => ALERT_MESSAGE.EVENT_TYPE_UPDATED)
		.with(EVENT_TYPE.EPISODE_CLEARED, () => ALERT_MESSAGE.EVENT_TYPE_CLEARED)
		.with(EVENT_TYPE.RECORD, () => ALERT_MESSAGE.EVENT_TYPE_RECORD)
		.exhaustive();

type TTimelineProps = { events: TEvent[] };

export const EpisodeTimeline: FC<TTimelineProps> = (props): ReactElement => (
	<ol className={styles.timeline}>
		{A.map(props.events, (event) => (
			<li key={event.id}>
				<span className={cx(styles.time, GLOBAL_CLASS.NUM)}>{formatClock(event.occurred_at)}</span>
				<StatusBadge tone={severityTone(event.severity)} label={typeLabel(event.type)} />
				<span>{ALERT_MESSAGE.KIND[event.kind]}</span>
				{event.occurrences > 1 ? (
					<span className={styles.muted}>{ALERT_MESSAGE.repeats(event.occurrences)}</span>
				) : null}
			</li>
		))}
	</ol>
);

type TMeasurementsProps = { alert: TAlert };

export const Measurements: FC<TMeasurementsProps> = (props): ReactElement => (
	<dl className={styles.metrics}>
		{A.map(metricRows(props.alert.metrics), (row) => (
			<div key={row.key}>
				<dt>{row.label}</dt>
				<dd className={GLOBAL_CLASS.NUM}>{row.value}</dd>
			</div>
		))}
	</dl>
);

type TAckHistoryProps = { acknowledgements: TAcknowledgement[] };

export const AckHistory: FC<TAckHistoryProps> = (props): ReactElement =>
	A.isEmpty(props.acknowledgements) ? (
		<p className={styles.padded}>{ALERT_MESSAGE.NO_HISTORY}</p>
	) : (
		<ul className={styles.history}>
			{A.map(props.acknowledgements, (ack) => (
				<li key={ack.at}>
					<p>
						<strong>{ack.supervisor_name}</strong>{" "}
						<span className={GLOBAL_CLASS.NUM}>{formatClock(ack.at)}</span>
					</p>
					<p>{ALERT_MESSAGE.ACTION[ack.action]}</p>
					{ack.note ? <p className={styles.muted}>{ack.note}</p> : null}
				</li>
			))}
		</ul>
	);

type TSnapshotProps = { snapshot: TAlertDetail["snapshot"] };

export const Snapshot: FC<TSnapshotProps> = (props): ReactElement =>
	props.snapshot === null ? (
		<p className={styles.padded}>{ALERT_MESSAGE.SNAPSHOT_OFF}</p>
	) : (
		<figure className={styles.snapshot}>
			<img
				src={`${JPEG_PREFIX}${props.snapshot.jpeg_base64}`}
				alt={ALERT_MESSAGE.SNAPSHOT_BLURRED}
			/>
			{props.snapshot.blurred ? <figcaption>{ALERT_MESSAGE.SNAPSHOT_BLURRED}</figcaption> : null}
		</figure>
	);
