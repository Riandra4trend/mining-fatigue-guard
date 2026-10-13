import { type UseQueryResult, useQuery } from "@tanstack/react-query";
import { api } from "#/lib/api/client";
import type { THealth } from "#/lib/api/types";
import { API_PATH, QUERY_KEY } from "#/shared/api";

export const useCentralHealth = (): UseQueryResult<THealth> =>
	useQuery({
		queryKey: QUERY_KEY.HEALTH,
		queryFn: () => api.get<THealth>(API_PATH.HEALTH),
		retry: false,
	});
