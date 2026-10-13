import { A } from "@mobily/ts-belt";
import { PauseCircle } from "lucide-react";
import type { FC, ReactElement } from "react";
import type { TShelf } from "#/lib/api/types";
import { formatShortClock } from "#/lib/format/time";
import { cx } from "#/lib/ui/classes";
import { ALERT_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import styles from "./live.module.css";

type TShelvedListProps = {
	shelves: TShelf[];
	pendingId: number | null;
	onUnshelve: (shelfId: number) => void;
};

const TITLE_ID = "shelved-title";

export const ShelvedList: FC<TShelvedListProps> = (props): ReactElement => (
	<section className={styles.shelved} aria-labelledby={TITLE_ID}>
		<h3 id={TITLE_ID} className={styles.shelvedTitle}>
			<PauseCircle aria-hidden="true" />
			{ALERT_MESSAGE.SHELVED_TITLE}
			<span className={cx(styles.shelvedCount, GLOBAL_CLASS.NUM)}>{A.length(props.shelves)}</span>
		</h3>
		<p className={styles.shelvedHint}>{ALERT_MESSAGE.SHELVED_HINT}</p>
		<ul className={styles.shelvedItems}>
			{A.map(props.shelves, (shelf) => (
				<li key={shelf.id} className={styles.shelf}>
					<div className={styles.shelfMain}>
						<p className={styles.shelfTitle}>
							<strong>{shelf.truck_id}</strong> {ALERT_MESSAGE.KIND[shelf.kind]}
						</p>
						<p className={cx(styles.shelfMeta, GLOBAL_CLASS.NUM)}>
							{ALERT_MESSAGE.shelvedUntil(formatShortClock(shelf.until))}
							{ALERT_MESSAGE.SEPARATOR}
							{ALERT_MESSAGE.hidden(shelf.hidden_alerts)}
						</p>
						<p className={styles.shelfReason}>{shelf.reason}</p>
						<p className={cx(styles.shelfMeta, GLOBAL_CLASS.NUM)}>
							{ALERT_MESSAGE.shelvedBy(shelf.shelved_by, formatShortClock(shelf.shelved_at))}
						</p>
					</div>
					<button
						type="button"
						className={styles.unshelve}
						disabled={props.pendingId === shelf.id}
						onClick={(): void => props.onUnshelve(shelf.id)}
					>
						{ALERT_MESSAGE.UNSHELVE}
					</button>
				</li>
			))}
		</ul>
	</section>
);
