import type { FC, ReactElement } from "react";
import { HEALTH_MESSAGE } from "#/messages";
import { APP_VERSION, GLOBAL_CLASS, HEALTH_OK, SERVICE_NAME } from "#/shared/app";
import styles from "../../_components/pages.module.css";
import { useCentralHealth } from "../_hooks/use-health";

export const HealthPage: FC = (): ReactElement => {
	const central = useCentralHealth();
	return (
		<main className={styles.page}>
			<h1 className={styles.title}>{HEALTH_MESSAGE.TITLE}</h1>
			<table className={styles.table} data-service={SERVICE_NAME}>
				<tbody>
					<tr>
						<th scope="row">{HEALTH_MESSAGE.DASHBOARD}</th>
						<td data-status={HEALTH_OK}>{HEALTH_MESSAGE.OK}</td>
						<td className={GLOBAL_CLASS.NUM}>{APP_VERSION}</td>
					</tr>
					<tr>
						<th scope="row">{HEALTH_MESSAGE.CENTRAL}</th>
						<td>
							{central.data?.status === HEALTH_OK ? HEALTH_MESSAGE.OK : HEALTH_MESSAGE.UNREACHABLE}
						</td>
						<td className={GLOBAL_CLASS.NUM}>{central.data?.version}</td>
					</tr>
					<tr>
						<th scope="row">{HEALTH_MESSAGE.DASHBOARDS}</th>
						<td className={GLOBAL_CLASS.NUM}>{central.data?.dashboards_connected}</td>
						<td />
					</tr>
				</tbody>
			</table>
		</main>
	);
};
