import type { FC, ReactElement } from "react";
import { cx } from "#/lib/ui/classes";
import { GLOBAL_CLASS } from "#/shared/app";
import type { TStatusTone } from "#/shared/severity";
import styles from "./status.module.css";
import { StatusShape } from "./status-shape";

type TStatusBadgeProps = {
	tone: TStatusTone;
	label: string;
	blinking?: boolean;
	filled?: boolean;
};

export const StatusBadge: FC<TStatusBadgeProps> = (props): ReactElement => {
	const classes = cx(
		styles.badge,
		styles[`badge-${props.tone}`],
		props.filled && styles.filled,
		props.blinking && GLOBAL_CLASS.BLINK,
	);
	return (
		<span className={classes}>
			<StatusShape tone={props.tone} size={12} />
			<span>{props.label}</span>
		</span>
	);
};
