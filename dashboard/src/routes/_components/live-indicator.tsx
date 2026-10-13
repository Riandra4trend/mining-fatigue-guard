import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { StatusShape } from "#/components/status-shape";
import { APP_MESSAGE } from "#/messages";
import { LIVE_STATUS, type TLiveStatus } from "#/shared/live";
import { STATUS_TONE } from "#/shared/severity";
import styles from "./app-shell.module.css";

type TLiveIndicatorProps = { status: TLiveStatus };

export const LiveIndicator: FC<TLiveIndicatorProps> = (props): ReactElement => {
	const tone = match(props.status)
		.with(LIVE_STATUS.LIVE, () => STATUS_TONE.NORMAL)
		.with(LIVE_STATUS.CONNECTING, () => STATUS_TONE.INFO)
		.with(LIVE_STATUS.RECONNECTING, () => STATUS_TONE.WARNING)
		.exhaustive();
	return (
		<span className={styles.live} role="status" aria-live="polite">
			<StatusShape tone={tone} size={10} />
			<span>{APP_MESSAGE.LIVE_STATUS[props.status]}</span>
		</span>
	);
};
