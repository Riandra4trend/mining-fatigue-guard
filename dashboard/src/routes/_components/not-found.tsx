import { Link } from "@tanstack/react-router";
import type { FC, ReactElement } from "react";
import { ALERT_MESSAGE, ERROR_MESSAGE } from "#/messages";
import { ROUTE } from "#/shared/app";
import styles from "./pages.module.css";

export const NotFound: FC = (): ReactElement => (
	<div className={styles.centered}>
		<p>{ERROR_MESSAGE.PAGE_NOT_FOUND}</p>
		<Link to={ROUTE.LIVE}>{ALERT_MESSAGE.BACK_TO_LIVE}</Link>
	</div>
);
