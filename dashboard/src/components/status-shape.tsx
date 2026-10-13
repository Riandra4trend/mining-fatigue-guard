import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { STATUS_TONE, type TStatusTone } from "#/shared/severity";
import styles from "./status.module.css";

type TStatusShapeProps = { tone: TStatusTone; size?: number };

const DEFAULT_SIZE = 14;

export const StatusShape: FC<TStatusShapeProps> = (props): ReactElement => {
	const size = props.size ?? DEFAULT_SIZE;
	const shape = match(props.tone)
		.with(STATUS_TONE.CRITICAL, () => <path d="M8 1 15 8 8 15 1 8Z" />)
		.with(STATUS_TONE.WARNING, () => <path d="M8 1.5 15 14.5H1Z" />)
		.with(STATUS_TONE.NORMAL, () => <circle cx="8" cy="8" r="6" />)
		.with(STATUS_TONE.INFO, () => <rect x="2" y="2" width="12" height="12" rx="2.5" />)
		.with(STATUS_TONE.UNKNOWN, () => <circle cx="8" cy="8" r="5.5" className={styles.hollow} />)
		.exhaustive();
	return (
		<svg
			className={styles[props.tone]}
			width={size}
			height={size}
			viewBox="0 0 16 16"
			aria-hidden="true"
			focusable="false"
		>
			{shape}
		</svg>
	);
};
