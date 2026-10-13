import { Outlet } from "@tanstack/react-router";
import type { FC, ReactElement } from "react";
import { useShell } from "../_hooks/use-shell";
import styles from "./app-shell.module.css";
import { NavRail } from "./nav-rail";
import { TopBar } from "./top-bar";

export const AppShell: FC = (): ReactElement => {
	const shell = useShell();
	return (
		<div className={styles.shell}>
			<TopBar
				siteName={shell.session?.site_name}
				supervisor={shell.session?.display_name}
				onSignOut={shell.signOut}
			/>
			<NavRail waiting={shell.waiting} />
			<main className={styles.main}>
				<Outlet />
			</main>
		</div>
	);
};
