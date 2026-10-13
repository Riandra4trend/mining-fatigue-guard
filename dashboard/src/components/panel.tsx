import type { FC, ReactElement, ReactNode } from "react";
import { cx } from "#/lib/ui/classes";
import styles from "./panel.module.css";

type TPanelProps = {
	title: string;
	subtitle?: string;
	actions?: ReactNode;
	children: ReactNode;
	className?: string;
	bodyClassName?: string;
};

export const Panel: FC<TPanelProps> = (props): ReactElement => (
	<section className={cx(styles.panel, props.className)} aria-label={props.title}>
		<header className={styles.header}>
			<div>
				<h2 className={styles.title}>{props.title}</h2>
				{props.subtitle ? <p className={styles.subtitle}>{props.subtitle}</p> : null}
			</div>
			{props.actions ? <div className={styles.actions}>{props.actions}</div> : null}
		</header>
		<div className={cx(styles.body, props.bodyClassName)}>{props.children}</div>
	</section>
);
