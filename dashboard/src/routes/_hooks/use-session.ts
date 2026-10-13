import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useCallback } from "react";
import { api } from "#/lib/api/client";
import type { TSession } from "#/lib/api/types";
import { clearToken } from "#/lib/auth/token-store";
import { API_PATH, QUERY_KEY } from "#/shared/api";
import { ROUTE } from "#/shared/app";

type TSessionState = { session: TSession | undefined; signOut: () => void };

export const useSession = (): TSessionState => {
	const query = useQuery({
		queryKey: QUERY_KEY.SESSION,
		queryFn: () => api.get<TSession>(API_PATH.SESSION),
	});
	const client = useQueryClient();
	const navigate = useNavigate();
	const signOut = useCallback((): void => {
		clearToken();
		client.clear();
		void navigate({ to: ROUTE.SIGN_IN });
	}, [client, navigate]);
	return { session: query.data, signOut };
};
