import type { FC, ReactElement } from "react";
import { useLivePage } from "../_hooks/use-live-page";
import { AckDialog } from "./ack-dialog";
import { AlertQueue } from "./alert-queue";
import styles from "./live.module.css";
import { PitMap } from "./pit-map";
import { ShelveDialog } from "./shelve-dialog";
import { TruckList } from "./truck-list";

export const LivePage: FC = (): ReactElement => {
	const page = useLivePage();
	return (
		<div className={styles.page}>
			<AlertQueue
				query={page.alerts}
				shelves={page.shelves}
				now={page.now}
				zoneNames={page.zoneNames}
				onAcknowledge={page.ack.open}
				onShelve={page.shelve.open}
				unshelve={page.unshelve}
			/>
			<div className={styles.side}>
				<PitMap
					site={page.site.data}
					siteError={page.site.error}
					trucks={page.trucks.data ?? []}
					alerts={page.alerts.data ?? []}
					selected={page.selected}
					className={styles.mapPanel}
				/>
				<TruckList
					trucks={page.trucks.data}
					zoneNames={page.zoneNames}
					selected={page.selected}
					onSelect={page.select}
					className={styles.trucksPanel}
				/>
			</div>
			<AckDialog form={page.ack} zoneName={page.zoneOf(page.ack.alert)} />
			<ShelveDialog form={page.shelve} zoneName={page.zoneOf(page.shelve.alert)} />
		</div>
	);
};
