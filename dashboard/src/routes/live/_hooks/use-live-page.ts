import type { UseQueryResult } from "@tanstack/react-query";
import { useState } from "react";
import type { TAlert, TShelf, TSite, TTruck } from "#/lib/api/types";
import { zoneNames } from "#/lib/map/markers";
import { useOpenAlerts, useShelves, useSite, useTrucks } from "../../_hooks/use-live-data";
import { useNow } from "../../_hooks/use-now";
import { type TAckForm, useAcknowledge } from "./use-acknowledge";
import { type TShelveForm, type TUnshelve, useShelve, useUnshelve } from "./use-shelve";

export type TLivePage = {
	now: Date;
	alerts: UseQueryResult<TAlert[]>;
	shelves: TShelf[];
	trucks: UseQueryResult<TTruck[]>;
	site: UseQueryResult<TSite>;
	zoneNames: Record<string, string>;
	selected: string | null;
	select: (truckId: string) => void;
	ack: TAckForm;
	shelve: TShelveForm;
	unshelve: TUnshelve;
	zoneOf: (alert: TAlert | null) => string | null;
};

export const useLivePage = (): TLivePage => {
	const site = useSite();
	const names = zoneNames(site.data);
	const [selected, setSelected] = useState<string | null>(null);
	return {
		now: useNow(),
		alerts: useOpenAlerts(),
		shelves: useShelves().data ?? [],
		trucks: useTrucks(),
		site,
		zoneNames: names,
		selected,
		select: (truckId: string): void =>
			setSelected((current) => (current === truckId ? null : truckId)),
		ack: useAcknowledge(),
		shelve: useShelve(),
		unshelve: useUnshelve(),
		zoneOf: (alert: TAlert | null): string | null =>
			alert?.zone_id ? (names[alert.zone_id] ?? null) : null,
	};
};
