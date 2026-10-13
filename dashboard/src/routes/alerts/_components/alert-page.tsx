import type { FC, ReactElement } from "react";
import { match, P } from "ts-pattern";
import { ErrorState, Skeleton } from "#/components/feedback";
import { Panel } from "#/components/panel";
import { SignalTrace } from "#/components/signal-trace/signal-trace";
import type { TAlertDetail } from "#/lib/api/types";
import { ALERT_MESSAGE } from "#/messages";
import { AckDialog } from "../../live/_components/ack-dialog";
import { ShelveDialog } from "../../live/_components/shelve-dialog";
import { type TAlertPage, useAlertPage } from "../_hooks/use-alert-page";
import { AlertHeader } from "./alert-header";
import styles from "./alert-page.module.css";
import { AckHistory, EpisodeTimeline, Measurements, Snapshot } from "./alert-sections";

type TAlertBodyProps = { alert: TAlertDetail; page: TAlertPage };

const AlertBody: FC<TAlertBodyProps> = (props): ReactElement => (
	<>
		<AlertHeader alert={props.alert} page={props.page} />
		<div className={styles.grid}>
			<div className={styles.column}>
				<Panel title={ALERT_MESSAGE.SIGNAL_TRACE}>
					<div className={styles.padded}>
						{props.alert.trace ? (
							<SignalTrace trace={props.alert.trace} />
						) : (
							<p className={styles.muted}>{ALERT_MESSAGE.NO_TRACE}</p>
						)}
					</div>
				</Panel>
				<Panel title={ALERT_MESSAGE.TIMELINE}>
					<EpisodeTimeline events={props.alert.events} />
				</Panel>
			</div>
			<div className={styles.column}>
				<Panel title={ALERT_MESSAGE.RESPONSE}>
					<p className={styles.padded}>{ALERT_MESSAGE.GUIDANCE[props.alert.kind]}</p>
				</Panel>
				<Panel title={ALERT_MESSAGE.METRICS}>
					<Measurements alert={props.alert} />
				</Panel>
				<Panel title={ALERT_MESSAGE.HISTORY}>
					<AckHistory acknowledgements={props.alert.acknowledgements} />
				</Panel>
				<Panel title={ALERT_MESSAGE.SNAPSHOT}>
					<Snapshot snapshot={props.alert.snapshot} />
				</Panel>
			</div>
		</div>
	</>
);

export const AlertPage: FC = (): ReactElement => {
	const page = useAlertPage();
	return (
		<div className={styles.page}>
			{match(page.detail)
				.with({ data: P.nonNullable }, (query) => <AlertBody alert={query.data} page={page} />)
				.with({ isError: true }, (query) => <ErrorState error={query.error} />)
				.otherwise(() => (
					<Skeleton rows={3} height={140} />
				))}
			<AckDialog form={page.ack} zoneName={page.zoneName} />
			<ShelveDialog form={page.shelve} zoneName={page.zoneName} />
		</div>
	);
};
