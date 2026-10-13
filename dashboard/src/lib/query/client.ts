import { A } from "@mobily/ts-belt";
import { QueryClient } from "@tanstack/react-query";
import { API_ERROR_CODE } from "#/shared/api";
import { TIMING } from "#/shared/app";
import { isApiError } from "../api/errors";

const MAX_RETRIES = 2;
const FINAL_CODES: string[] = [
	API_ERROR_CODE.UNAUTHENTICATED,
	API_ERROR_CODE.NOT_FOUND,
	API_ERROR_CODE.VALIDATION,
	API_ERROR_CODE.ALREADY_ACKNOWLEDGED,
	API_ERROR_CODE.NOT_ACKNOWLEDGEABLE,
	API_ERROR_CODE.NOT_SHELVABLE,
	API_ERROR_CODE.ALREADY_SHELVED,
	API_ERROR_CODE.SHELF_ENDED,
];

export const shouldRetry = (failures: number, error: unknown): boolean =>
	failures < MAX_RETRIES && !(isApiError(error) && A.includes(FINAL_CODES, error.code));

export const makeQueryClient = (): QueryClient =>
	new QueryClient({
		defaultOptions: {
			queries: {
				staleTime: TIMING.STALE_MS,
				refetchOnWindowFocus: false,
				retry: shouldRetry,
			},
			mutations: { retry: false },
		},
	});
