import { Link } from "@tanstack/react-router";
import { ArrowLeft, PauseCircle } from "lucide-react";
import type { FC, ReactElement } from "react";
import { StatusBadge } from "#/components/status-badge";
import { isBlinking } from "#/lib/alerts/queue";
import { alertSummary } from "#/lib/alerts/summary";
import type { TAlertDetail } from "#/lib/api/types";
import { formatClock, formatDate, formatShortClock } from "#/lib/format/time";
import { severityTone } from "#/lib/status";
import { cx } from "#/lib/ui/classes";
import { ALERT_MESSAGE } from "#/messages";
import { GLOBAL_CLASS, ROUTE } from "#/shared/app";
import type { TAlertPage } from "../_hooks/use-alert-page";
import styles from "./alert-page.module.css";

type TAlertHeaderProps = { alert: TAlertDetail; page: TAlertPage };

export const AlertHeader: FC<TAlertHeaderProps> = (props): ReactElement => {
	const alert = props.alert;
	return (
		<>
			<Link to={ROUTE.LIVE} className={styles.back}>
				<ArrowLeft aria-hidden="true" /> {ALERT_MESSAGE.BACK_TO_LIVE}
			</Link>
			<header className={styles.header}>
				<div className={styles.headline}>
					<StatusBadge
						tone={severityTone(alert.severity)}
						label={ALERT_MESSAGE.SEVERITY[alert.severity]}
						filled={alert.acknowledged_at === null}
						blinking={isBlinking(alert)}
					/>
					<h1 className={styles.title}>{ALERT_MESSAGE.KIND[alert.kind]}</h1>
					<p className={styles.summary}>{alertSummary(alert)}</p>
					<p className={styles.meta}>
						<strong>{alert.truck_id}</strong>
						<span>{alert.operator_name}</span>
						<span>{props.page.zoneName}</span>
						<span className={GLOBAL_CLASS.NUM}>
							{ALERT_MESSAGE.OPENED} {formatDate(alert.opened_at)} {formatClock(alert.opened_at)}
						</span>
						<span>{ALERT_MESSAGE.STATE[alert.state]}</span>
					</p>
					{props.page.causes ? (
						<p className={styles.meta}>
							<span>{ALERT_MESSAGE.CAUSES}</span>
							<strong>{props.page.causes}</strong>
						</p>
					) : null}
					{alert.shelved_until ? (
						<p className={cx(styles.shelvedNote, GLOBAL_CLASS.NUM)}>
							<PauseCircle aria-hidden="true" />
							{ALERT_MESSAGE.shelvedUntil(formatShortClock(alert.shelved_until))}
						</p>
					) : null}
				</div>
				<div className={styles.buttons}>
					{props.page.canShelve ? (
						<button
							type="button"
							className={styles.secondary}
							onClick={(): void => props.page.shelve.open(alert)}
						>
							{ALERT_MESSAGE.SHELVE}
						</button>
					) : null}
					{props.page.canAcknowledge ? (
						<button
							type="button"
							className={styles.ack}
							onClick={(): void => props.page.ack.open(alert)}
						>
							{ALERT_MESSAGE.ACKNOWLEDGE}
						</button>
					) : null}
				</div>
			</header>
		</>
	);
};
