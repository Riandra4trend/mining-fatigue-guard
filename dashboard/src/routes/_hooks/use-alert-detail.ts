import { type UseQueryResult, useQuery } from "@tanstack/react-query";
import { api } from "#/lib/api/client";
import type { TAlertDetail } from "#/lib/api/types";
import { alertPath, QUERY_KEY } from "#/shared/api";

export const useAlertDetail = (alertId: number | null): UseQueryResult<TAlertDetail> =>
	useQuery({
		queryKey: [...QUERY_KEY.ALERT, alertId],
		queryFn: () => api.get<TAlertDetail>(alertPath(alertId ?? 0)),
		enabled: alertId !== null,
	});
