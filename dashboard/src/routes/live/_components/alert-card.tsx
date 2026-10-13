import { A } from "@mobily/ts-belt";
import { Link } from "@tanstack/react-router";
import type { FC, ReactElement } from "react";
import { StatusBadge } from "#/components/status-badge";
import { alertChips } from "#/lib/alerts/chips";
import { isBlinking } from "#/lib/alerts/queue";
import { alertSummary } from "#/lib/alerts/summary";
import type { TAlert } from "#/lib/api/types";
import { formatSpeed } from "#/lib/format/number";
import { formatAge } from "#/lib/format/time";
import { severityTone } from "#/lib/status";
import { cx } from "#/lib/ui/classes";
import { ALERT_MESSAGE } from "#/messages";
import { GLOBAL_CLASS, ROUTE } from "#/shared/app";
import styles from "./alert-card.module.css";

type TAlertCardProps = {
	alert: TAlert;
	now: Date;
	zoneName: string | null;
	onAcknowledge: (alert: TAlert) => void;
	onShelve: (alert: TAlert) => void;
};

type TCardActionsProps = Omit<TAlertCardProps, "now" | "zoneName">;

const CardActions: FC<TCardActionsProps> = (props): ReactElement =>
	props.alert.acknowledged_at === null ? (
		<div className={styles.buttons}>
			{props.alert.shelvable ? (
				<button
					type="button"
					className={styles.shelve}
					onClick={(): void => props.onShelve(props.alert)}
				>
					{ALERT_MESSAGE.SHELVE}
				</button>
			) : null}
			<button
				type="button"
				className={styles.ack}
				onClick={(): void => props.onAcknowledge(props.alert)}
			>
				{ALERT_MESSAGE.ACKNOWLEDGE}
			</button>
		</div>
	) : (
		<span className={styles.handledBy}>
			{props.alert.acknowledged_by}
			{props.alert.ack_action
				? `${ALERT_MESSAGE.SEPARATOR}${ALERT_MESSAGE.ACTION[props.alert.ack_action]}`
				: null}
		</span>
	);

export const AlertCard: FC<TAlertCardProps> = (props): ReactElement => {
	const alert = props.alert;
	const waiting = alert.acknowledged_at === null;
	return (
		<article
			className={cx(styles.card, styles[alert.severity], waiting ? styles.waiting : styles.handled)}
			aria-label={`${ALERT_MESSAGE.SEVERITY[alert.severity]} ${ALERT_MESSAGE.KIND[alert.kind]} ${alert.truck_id}`}
		>
			<div className={styles.row}>
				<StatusBadge
					tone={severityTone(alert.severity)}
					label={ALERT_MESSAGE.SEVERITY[alert.severity]}
					filled={waiting}
					blinking={isBlinking(alert)}
				/>
				<span className={cx(styles.age, GLOBAL_CLASS.NUM)}>
					{formatAge(alert.opened_at, props.now)}
				</span>
			</div>
			<Link to={ROUTE.ALERT} params={{ alertId: String(alert.id) }} className={styles.kind}>
				{ALERT_MESSAGE.KIND[alert.kind]}
			</Link>
			<p className={styles.summary}>{alertSummary(alert)}</p>
			<p className={styles.where}>
				<span className={styles.truck}>{alert.truck_id}</span>
				<span>{alert.operator_name}</span>
				<span>{props.zoneName}</span>
				<span className={GLOBAL_CLASS.NUM}>{formatSpeed(alert.speed_kmh)}</span>
			</p>
			<div className={styles.row}>
				<ul className={styles.chips}>
					{A.map(alertChips(alert), (chip) => (
						<li key={chip} className={styles.chip}>
							{chip}
						</li>
					))}
				</ul>
				<CardActions alert={alert} onAcknowledge={props.onAcknowledge} onShelve={props.onShelve} />
			</div>
		</article>
	);
};
