import { A } from "@mobily/ts-belt";
import type { UseQueryResult } from "@tanstack/react-query";
import type { FC, ReactElement } from "react";
import { match, P } from "ts-pattern";
import { EmptyState, ErrorState, Skeleton } from "#/components/feedback";
import { Panel } from "#/components/panel";
import { waitingCount } from "#/lib/alerts/queue";
import type { TAlert, TShelf } from "#/lib/api/types";
import { cx } from "#/lib/ui/classes";
import { LIVE_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import type { TUnshelve } from "../_hooks/use-shelve";
import { AlertCard } from "./alert-card";
import styles from "./live.module.css";
import { ShelvedList } from "./shelved-list";

type TAlertQueueProps = {
	query: UseQueryResult<TAlert[]>;
	shelves: TShelf[];
	now: Date;
	zoneNames: Record<string, string>;
	onAcknowledge: (alert: TAlert) => void;
	onShelve: (alert: TAlert) => void;
	unshelve: TUnshelve;
};

type TQueueListProps = Omit<TAlertQueueProps, "query" | "shelves" | "unshelve"> & {
	alerts: TAlert[];
};

const QueueList: FC<TQueueListProps> = (props): ReactElement =>
	A.isEmpty(props.alerts) ? (
		<EmptyState title={LIVE_MESSAGE.QUEUE_EMPTY_TITLE} body={LIVE_MESSAGE.QUEUE_EMPTY_BODY} />
	) : (
		<ol className={styles.queue}>
			{A.map(props.alerts, (alert) => (
				<li key={alert.id}>
					<AlertCard
						alert={alert}
						now={props.now}
						zoneName={alert.zone_id ? (props.zoneNames[alert.zone_id] ?? null) : null}
						onAcknowledge={props.onAcknowledge}
						onShelve={props.onShelve}
					/>
				</li>
			))}
		</ol>
	);

export const AlertQueue: FC<TAlertQueueProps> = (props): ReactElement => {
	const alerts = props.query.data ?? [];
	const body = match(props.query)
		.with({ isPending: true }, () => <Skeleton rows={4} height={124} />)
		.with({ isError: true, data: P.nullish }, () => (
			<ErrorState error={props.query.error} onRetry={(): void => void props.query.refetch()} />
		))
		.otherwise(() => (
			<QueueList
				alerts={alerts}
				now={props.now}
				zoneNames={props.zoneNames}
				onAcknowledge={props.onAcknowledge}
				onShelve={props.onShelve}
			/>
		));
	return (
		<Panel
			title={LIVE_MESSAGE.QUEUE_TITLE}
			subtitle={LIVE_MESSAGE.QUEUE_SUBTITLE}
			className={styles.queuePanel}
			actions={
				<span className={cx(styles.count, GLOBAL_CLASS.NUM)}>
					{LIVE_MESSAGE.waiting(waitingCount(alerts))}
				</span>
			}
		>
			{body}
			{A.isEmpty(props.shelves) ? null : (
				<ShelvedList
					shelves={props.shelves}
					pendingId={props.unshelve.pendingId}
					onUnshelve={props.unshelve.unshelve}
				/>
			)}
		</Panel>
	);
};
