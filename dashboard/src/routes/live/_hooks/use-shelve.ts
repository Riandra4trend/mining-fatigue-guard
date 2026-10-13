import { type QueryClient, useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useState } from "react";
import { api } from "#/lib/api/client";
import type { TAlert, TShelf, TShelveRequest } from "#/lib/api/types";
import { DEFAULT_SHELVE_MINUTES, SHELVE_REASON_MIN, type TShelveMinutes } from "#/shared/alerts";
import { QUERY_KEY, shelvePath, unshelvePath } from "#/shared/api";

export type TShelveForm = {
	alert: TAlert | null;
	minutes: TShelveMinutes;
	reason: string;
	canSubmit: boolean;
	saving: boolean;
	error: unknown;
	open: (alert: TAlert) => void;
	close: () => void;
	setMinutes: (minutes: TShelveMinutes) => void;
	setReason: (reason: string) => void;
	submit: () => void;
};

const refreshShelving = (client: QueryClient): void => {
	void client.invalidateQueries({ queryKey: QUERY_KEY.ALERTS_OPEN });
	void client.invalidateQueries({ queryKey: QUERY_KEY.ALERTS_SHELVED });
	void client.invalidateQueries({ queryKey: QUERY_KEY.SHELVES });
	void client.invalidateQueries({ queryKey: QUERY_KEY.TRUCKS });
};

export const useShelve = (): TShelveForm => {
	const client = useQueryClient();
	const [alert, setAlert] = useState<TAlert | null>(null);
	const [minutes, setMinutes] = useState<TShelveMinutes>(DEFAULT_SHELVE_MINUTES);
	const [reason, setReason] = useState("");
	const mutation = useMutation({
		mutationFn: (input: TShelveRequest): Promise<TShelf> =>
			api.post<TShelf>(shelvePath(input.id), input.body),
		onSuccess: (): void => {
			refreshShelving(client);
			setAlert(null);
		},
	});
	const open = useCallback(
		(next: TAlert): void => {
			mutation.reset();
			setMinutes(DEFAULT_SHELVE_MINUTES);
			setReason("");
			setAlert(next);
		},
		[mutation],
	);
	const submit = (): void => {
		if (alert === null) return;
		mutation.mutate({ id: alert.id, body: { minutes, reason: reason.trim() } });
	};
	return {
		alert,
		minutes,
		reason,
		canSubmit: !mutation.isPending && reason.trim().length >= SHELVE_REASON_MIN,
		saving: mutation.isPending,
		error: mutation.error,
		open,
		close: (): void => setAlert(null),
		setMinutes,
		setReason,
		submit,
	};
};

export type TUnshelve = { unshelve: (shelfId: number) => void; pendingId: number | null };

export const useUnshelve = (): TUnshelve => {
	const client = useQueryClient();
	const mutation = useMutation({
		mutationFn: (shelfId: number): Promise<TShelf> => api.post<TShelf>(unshelvePath(shelfId), {}),
		onSettled: (): void => refreshShelving(client),
	});
	return {
		unshelve: (shelfId: number): void => mutation.mutate(shelfId),
		pendingId: mutation.isPending ? (mutation.variables ?? null) : null,
	};
};
