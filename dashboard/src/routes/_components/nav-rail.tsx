import { A } from "@mobily/ts-belt";
import { Link } from "@tanstack/react-router";
import { Activity, BarChart3, SlidersHorizontal, Truck } from "lucide-react";
import type { FC, ReactElement } from "react";
import { cx } from "#/lib/ui/classes";
import { APP_MESSAGE } from "#/messages";
import { GLOBAL_CLASS, ROUTE } from "#/shared/app";
import styles from "./app-shell.module.css";

type TNavItem = {
	to: string;
	label: string;
	icon: FC<{ className?: string; "aria-hidden"?: boolean }>;
};

const ITEMS: TNavItem[] = [
	{ to: ROUTE.LIVE, label: APP_MESSAGE.NAV_LIVE, icon: Activity },
	{ to: ROUTE.FLEET, label: APP_MESSAGE.NAV_FLEET, icon: Truck },
	{ to: ROUTE.REPORTS, label: APP_MESSAGE.NAV_REPORTS, icon: BarChart3 },
	{ to: ROUTE.SETTINGS, label: APP_MESSAGE.NAV_SETTINGS, icon: SlidersHorizontal },
];

type TNavRailProps = { waiting: number };

export const NavRail: FC<TNavRailProps> = (props): ReactElement => (
	<nav className={styles.nav} aria-label={APP_MESSAGE.NAV_LABEL}>
		{A.map(ITEMS, (item) => (
			<Link
				key={item.to}
				to={item.to}
				className={styles.navItem}
				activeProps={{ className: styles.navActive, "aria-current": "page" }}
			>
				<span className={styles.navIcon}>
					<item.icon aria-hidden={true} />
					{item.to === ROUTE.LIVE && props.waiting > 0 ? (
						<span className={cx(styles.navCount, GLOBAL_CLASS.NUM)}>{props.waiting}</span>
					) : null}
				</span>
				<span className={styles.navLabel}>{item.label}</span>
			</Link>
		))}
	</nav>
);
