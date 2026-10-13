import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { errorText } from "#/components/feedback";
import { StatusBadge } from "#/components/status-badge";
import { alertSummary } from "#/lib/alerts/summary";
import { formatClock } from "#/lib/format/time";
import { severityTone } from "#/lib/status";
import { cx } from "#/lib/ui/classes";
import { ALERT_MESSAGE } from "#/messages";
import { REASON_MAX, SHELVE_MINUTES } from "#/shared/alerts";
import { GLOBAL_CLASS } from "#/shared/app";
import { useDialog } from "../_hooks/use-dialog";
import type { TShelveForm } from "../_hooks/use-shelve";
import styles from "./ack-dialog.module.css";

type TShelveDialogProps = { form: TShelveForm; zoneName: string | null };

const REASON_ID = "shelve-reason";
const TITLE_ID = "shelve-title";
const DURATION_FIELD = "duration";

export const ShelveDialog: FC<TShelveDialogProps> = (props): ReactElement => {
	const form = props.form;
	const ref = useDialog(form.alert !== null, form.close);
	const alert = form.alert;
	return (
		<dialog ref={ref} className={styles.dialog} aria-labelledby={TITLE_ID}>
			{alert === null ? null : (
				<form
					method="dialog"
					className={styles.form}
					onSubmit={(event): void => {
						event.preventDefault();
						form.submit();
					}}
				>
					<header className={styles.header}>
						<StatusBadge
							tone={severityTone(alert.severity)}
							label={ALERT_MESSAGE.SEVERITY[alert.severity]}
						/>
						<h2 id={TITLE_ID} className={styles.title}>
							{ALERT_MESSAGE.SHELVE_TITLE}
						</h2>
					</header>
					<p className={styles.kind}>
						{ALERT_MESSAGE.KIND[alert.kind]}
						<span className={styles.muted}>{alertSummary(alert)}</span>
					</p>
					<p className={styles.where}>
						<strong>{alert.truck_id}</strong> {alert.operator_name} {props.zoneName}
						<span className={GLOBAL_CLASS.NUM}>{formatClock(alert.opened_at)}</span>
					</p>
					<div className={styles.guidance}>
						<p>{ALERT_MESSAGE.SHELVE_BODY}</p>
					</div>
					<fieldset className={cx(styles.actions, styles.durations)}>
						<legend className={styles.label}>{ALERT_MESSAGE.SHELVE_FOR}</legend>
						{A.map(SHELVE_MINUTES, (minutes) => (
							<label
								key={minutes}
								className={form.minutes === minutes ? styles.chosen : styles.option}
							>
								<input
									type="radio"
									name={DURATION_FIELD}
									value={minutes}
									checked={form.minutes === minutes}
									onChange={(): void => form.setMinutes(minutes)}
								/>
								<span className={cx(styles.optionTitle, GLOBAL_CLASS.NUM)}>
									{ALERT_MESSAGE.duration(minutes)}
								</span>
							</label>
						))}
					</fieldset>
					<label htmlFor={REASON_ID} className={styles.label}>
						{ALERT_MESSAGE.SHELVE_REASON}
					</label>
					<textarea
						id={REASON_ID}
						className={styles.note}
						rows={2}
						maxLength={REASON_MAX}
						required
						placeholder={ALERT_MESSAGE.SHELVE_REASON_PLACEHOLDER}
						value={form.reason}
						onChange={(event): void => form.setReason(event.target.value)}
					/>
					{form.error ? (
						<p className={styles.error} role="alert">
							{errorText(form.error)}
						</p>
					) : null}
					<footer className={styles.footer}>
						<button type="button" className={styles.secondary} onClick={form.close}>
							{ALERT_MESSAGE.CANCEL}
						</button>
						<button type="submit" className={styles.primary} disabled={!form.canSubmit}>
							{form.saving ? ALERT_MESSAGE.SHELVING : ALERT_MESSAGE.SHELVE}
						</button>
					</footer>
				</form>
			)}
		</dialog>
	);
};
