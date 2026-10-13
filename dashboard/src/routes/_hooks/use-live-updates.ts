import { A } from "@mobily/ts-belt";
import { type QueryClient, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { match } from "ts-pattern";
import { upsertAlert } from "#/lib/alerts/queue";
import type { TAlert, TTruck } from "#/lib/api/types";
import { readToken } from "#/lib/auth/token-store";
import { connectLive, liveUrl, type TLiveMessage } from "#/lib/live/socket";
import { QUERY_KEY } from "#/shared/api";
import { LIVE_TYPE } from "#/shared/live";
import { setLiveStatus } from "./live-status";

const upsertTruck = (trucks: TTruck[] | undefined, truck: TTruck): TTruck[] | undefined =>
	trucks === undefined
		? trucks
		: (A.map(trucks, (item) => (item.truck_id === truck.truck_id ? truck : item)) as TTruck[]);

export const applyLiveMessage = (client: QueryClient, message: TLiveMessage): void =>
	match(message.type)
		.with(LIVE_TYPE.ALERT, () => {
			const alert = message.alert as TAlert;
			client.setQueryData<TAlert[]>(QUERY_KEY.ALERTS_OPEN, (alerts) =>
				alerts === undefined ? alerts : upsertAlert(alerts, alert),
			);
			void client.invalidateQueries({ queryKey: [...QUERY_KEY.ALERT, alert.id] });
			void client.invalidateQueries({ queryKey: QUERY_KEY.ALERTS_RECENT });
			void client.invalidateQueries({ queryKey: QUERY_KEY.ALERTS_SHELVED });
			void client.invalidateQueries({ queryKey: QUERY_KEY.TRUCKS });
		})
		.with(LIVE_TYPE.SHELF, () => {
			void client.invalidateQueries({ queryKey: QUERY_KEY.SHELVES });
			void client.invalidateQueries({ queryKey: QUERY_KEY.REPORT });
		})
		.with(LIVE_TYPE.TRUCK, () => {
			client.setQueryData<TTruck[]>(QUERY_KEY.TRUCKS, (trucks) =>
				upsertTruck(trucks, message.truck as TTruck),
			);
		})
		.with(LIVE_TYPE.EVENT, () => {
			void client.invalidateQueries({ queryKey: QUERY_KEY.EVENTS });
		})
		.with(LIVE_TYPE.CONFIG, () => {
			void client.invalidateQueries({ queryKey: QUERY_KEY.CONFIG });
		})
		.otherwise(() => undefined);

export const useLiveUpdates = (onUnauthenticated: () => void): void => {
	const client = useQueryClient();
	useEffect((): (() => void) => {
		const token = readToken() ?? "";
		return connectLive(liveUrl(window.location), token, {
			onMessage: (message) => applyLiveMessage(client, message),
			onStatus: setLiveStatus,
			onUnauthenticated,
		});
	}, [client, onUnauthenticated]);
};
