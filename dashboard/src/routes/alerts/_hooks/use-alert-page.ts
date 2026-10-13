import { A } from "@mobily/ts-belt";
import type { UseQueryResult } from "@tanstack/react-query";
import { useParams } from "@tanstack/react-router";
import { isShelved } from "#/lib/alerts/queue";
import type { TAlertDetail } from "#/lib/api/types";
import { zoneNames } from "#/lib/map/markers";
import { ALERT_MESSAGE, FORMAT_MESSAGE } from "#/messages";
import { useAlertDetail } from "../../_hooks/use-alert-detail";
import { useSite } from "../../_hooks/use-live-data";
import { type TAckForm, useAcknowledge } from "../../live/_hooks/use-acknowledge";
import { type TShelveForm, useShelve } from "../../live/_hooks/use-shelve";

export type TAlertPage = {
	detail: UseQueryResult<TAlertDetail>;
	zoneName: string | null;
	causes: string | null;
	canAcknowledge: boolean;
	canShelve: boolean;
	ack: TAckForm;
	shelve: TShelveForm;
};

const MIN_CAUSES = 2;

const causeList = (alert: TAlertDetail | undefined): string | null =>
	alert === undefined || A.length(alert.causes) < MIN_CAUSES
		? null
		: A.join(
				A.map(alert.causes, (cause) => ALERT_MESSAGE.KIND[cause]),
				FORMAT_MESSAGE.LIST_SEPARATOR,
			);

export const useAlertPage = (): TAlertPage => {
	const params = useParams({ strict: false });
	const alertId = Number(params.alertId);
	const detail = useAlertDetail(Number.isFinite(alertId) ? alertId : null);
	const site = useSite();
	const alert = detail.data;
	const zone = alert?.zone_id ?? null;
	const waiting = alert?.requires_ack === true && alert.acknowledged_at === null;
	return {
		detail,
		zoneName: zone === null ? null : (zoneNames(site.data)[zone] ?? zone),
		causes: causeList(alert),
		canAcknowledge: waiting,
		canShelve: alert !== undefined && waiting && alert.shelvable && !isShelved(alert),
		ack: useAcknowledge(),
		shelve: useShelve(),
	};
};
