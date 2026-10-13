import type { FC, ReactElement } from "react";
import { StatusShape } from "#/components/status-shape";
import { LIVE_MESSAGE } from "#/messages";
import { STATUS_TONE } from "#/shared/severity";
import styles from "./pit-map.module.css";

export const MapLegend: FC = (): ReactElement => (
	<ul className={styles.legend}>
		<li>
			<StatusShape tone={STATUS_TONE.NORMAL} size={12} />
			{LIVE_MESSAGE.LEGEND_NORMAL}
		</li>
		<li>
			<StatusShape tone={STATUS_TONE.WARNING} size={12} />
			{LIVE_MESSAGE.LEGEND_CAUTION}
		</li>
		<li>
			<StatusShape tone={STATUS_TONE.CRITICAL} size={12} />
			{LIVE_MESSAGE.LEGEND_ALARM}
		</li>
		<li>
			<StatusShape tone={STATUS_TONE.UNKNOWN} size={12} />
			{LIVE_MESSAGE.LEGEND_UNKNOWN}
		</li>
		<li>
			<span className={styles.hatchSwatch} aria-hidden="true" />
			{LIVE_MESSAGE.LEGEND_NO_STOP}
		</li>
	</ul>
);
