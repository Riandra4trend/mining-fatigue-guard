import { type UseQueryResult, useQuery } from "@tanstack/react-query";
import { api } from "#/lib/api/client";
import type { TAlert, TConfig, TShelf, TSite, TTruck } from "#/lib/api/types";
import { API_PATH, QUERY_KEY } from "#/shared/api";
import { TIMING } from "#/shared/app";

export const useOpenAlerts = (): UseQueryResult<TAlert[]> =>
	useQuery({
		queryKey: QUERY_KEY.ALERTS_OPEN,
		queryFn: () => api.get<TAlert[]>(API_PATH.ALERTS),
		refetchInterval: TIMING.REFETCH_MS,
	});

export const useShelves = (): UseQueryResult<TShelf[]> =>
	useQuery({
		queryKey: QUERY_KEY.SHELVES,
		queryFn: () => api.get<TShelf[]>(API_PATH.SHELVES),
		refetchInterval: TIMING.REFETCH_MS,
	});

export const useTrucks = (): UseQueryResult<TTruck[]> =>
	useQuery({
		queryKey: QUERY_KEY.TRUCKS,
		queryFn: () => api.get<TTruck[]>(API_PATH.TRUCKS),
		refetchInterval: TIMING.REFETCH_MS,
	});

export const useSite = (): UseQueryResult<TSite> =>
	useQuery({
		queryKey: QUERY_KEY.SITE,
		queryFn: () => api.get<TSite>(API_PATH.SITE),
		staleTime: Number.POSITIVE_INFINITY,
	});

export const useConfig = (): UseQueryResult<TConfig> =>
	useQuery({
		queryKey: QUERY_KEY.CONFIG,
		queryFn: () => api.get<TConfig>(API_PATH.CONFIG),
	});
