import { A } from "@mobily/ts-belt";
import { type UseQueryResult, useQuery } from "@tanstack/react-query";
import { api } from "#/lib/api/client";
import type { TConfig, TSite, TTruck } from "#/lib/api/types";
import { API_PATH, QUERY_KEY } from "#/shared/api";
import { CONNECTIVITY, OPERATOR_STATE } from "#/shared/fleet";
import { useSite, useTrucks } from "../../_hooks/use-live-data";

export type TFleetSummary = {
	reporting: number;
	attention: number;
	backlog: number;
	silent: number;
};

export const fleetSummary = (trucks: TTruck[]): TFleetSummary => ({
	reporting: A.length(A.filter(trucks, (truck) => truck.connectivity === CONNECTIVITY.ONLINE)),
	attention: A.length(
		A.filter(
			trucks,
			(truck) =>
				truck.state === OPERATOR_STATE.ALARM ||
				truck.state === OPERATOR_STATE.CAUTION ||
				truck.open_alerts > 0,
		),
	),
	backlog: A.reduce(trucks, 0, (sum, truck) => sum + (truck.outbox_depth ?? 0)),
	silent: A.length(A.filter(trucks, (truck) => truck.connectivity === CONNECTIVITY.OFFLINE)),
});

export type TFleetData = {
	trucks: UseQueryResult<TTruck[]>;
	site: UseQueryResult<TSite>;
	configVersion: number | undefined;
};

export const useFleet = (): TFleetData => {
	const config = useQuery({
		queryKey: QUERY_KEY.CONFIG,
		queryFn: () => api.get<TConfig>(API_PATH.CONFIG),
	});
	return { trucks: useTrucks(), site: useSite(), configVersion: config.data?.version };
};
