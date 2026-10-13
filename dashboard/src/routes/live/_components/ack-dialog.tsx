import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { errorText } from "#/components/feedback";
import { SignalTrace } from "#/components/signal-trace/signal-trace";
import { StatusBadge } from "#/components/status-badge";
import { alertSummary } from "#/lib/alerts/summary";
import { formatClock } from "#/lib/format/time";
import { severityTone } from "#/lib/status";
import { ALERT_MESSAGE } from "#/messages";
import { ACK_ACTIONS, NOTE_MAX } from "#/shared/alerts";
import { GLOBAL_CLASS } from "#/shared/app";
import { useAlertDetail } from "../../_hooks/use-alert-detail";
import type { TAckForm } from "../_hooks/use-acknowledge";
import { useDialog } from "../_hooks/use-dialog";
import styles from "./ack-dialog.module.css";

type TAckDialogProps = { form: TAckForm; zoneName: string | null };

const NOTE_ID = "ack-note";
const TITLE_ID = "ack-title";
const ACTION_FIELD = "action";

export const AckDialog: FC<TAckDialogProps> = (props): ReactElement => {
	const form = props.form;
	const ref = useDialog(form.alert !== null, form.close);
	const detail = useAlertDetail(form.alert?.id ?? null);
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
							filled
						/>
						<h2 id={TITLE_ID} className={styles.title}>
							{ALERT_MESSAGE.ACKNOWLEDGE_TITLE}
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
						<p className={styles.label}>{ALERT_MESSAGE.RESPONSE}</p>
						<p>{ALERT_MESSAGE.GUIDANCE[alert.kind]}</p>
					</div>
					{detail.data?.trace ? <SignalTrace trace={detail.data.trace} /> : null}
					<fieldset className={styles.actions}>
						<legend className={styles.label}>{ALERT_MESSAGE.ACTION_LEGEND}</legend>
						{A.map(ACK_ACTIONS, (action) => (
							<label
								key={action}
								className={form.action === action ? styles.chosen : styles.option}
							>
								<input
									type="radio"
									name={ACTION_FIELD}
									value={action}
									checked={form.action === action}
									onChange={(): void => form.setAction(action)}
								/>
								<span className={styles.optionTitle}>{ALERT_MESSAGE.ACTION[action]}</span>
								<span className={styles.muted}>{ALERT_MESSAGE.ACTION_HINT[action]}</span>
							</label>
						))}
					</fieldset>
					<label htmlFor={NOTE_ID} className={styles.label}>
						{ALERT_MESSAGE.NOTE_LABEL}{" "}
						<span className={styles.muted}>
							{form.noteRequired ? ALERT_MESSAGE.NOTE_REQUIRED : ALERT_MESSAGE.NOTE_OPTIONAL}
						</span>
					</label>
					<textarea
						id={NOTE_ID}
						className={styles.note}
						rows={2}
						maxLength={NOTE_MAX}
						required={form.noteRequired}
						placeholder={ALERT_MESSAGE.NOTE_PLACEHOLDER}
						value={form.note}
						onChange={(event): void => form.setNote(event.target.value)}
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
							{form.saving ? ALERT_MESSAGE.ACKNOWLEDGING : ALERT_MESSAGE.ACKNOWLEDGE}
						</button>
					</footer>
				</form>
			)}
		</dialog>
	);
};
