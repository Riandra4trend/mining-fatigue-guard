import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useState } from "react";
import { upsertAlert } from "#/lib/alerts/queue";
import { api } from "#/lib/api/client";
import { isApiError } from "#/lib/api/errors";
import type { TAckRequest, TAlert } from "#/lib/api/types";
import { ACK_ACTION, type TAckAction } from "#/shared/alerts";
import { API_ERROR_CODE, acknowledgePath, QUERY_KEY } from "#/shared/api";

export type TAckForm = {
	alert: TAlert | null;
	action: TAckAction;
	note: string;
	noteRequired: boolean;
	canSubmit: boolean;
	saving: boolean;
	error: unknown;
	open: (alert: TAlert) => void;
	close: () => void;
	setAction: (action: TAckAction) => void;
	setNote: (note: string) => void;
	submit: () => void;
};

export const useAcknowledge = (): TAckForm => {
	const client = useQueryClient();
	const [alert, setAlert] = useState<TAlert | null>(null);
	const [action, setAction] = useState<TAckAction>(ACK_ACTION.RADIO_CALL);
	const [note, setNote] = useState("");
	const mutation = useMutation({
		mutationFn: (input: TAckRequest): Promise<TAlert> =>
			api.post<TAlert>(acknowledgePath(input.id), input.body),
		onSuccess: (updated: TAlert): void => {
			client.setQueryData<TAlert[]>(QUERY_KEY.ALERTS_OPEN, (alerts) =>
				alerts === undefined ? alerts : upsertAlert(alerts, updated),
			);
			void client.invalidateQueries({ queryKey: [...QUERY_KEY.ALERT, updated.id] });
			setAlert(null);
		},
		onError: (error: unknown): void => {
			if (isApiError(error) && error.code === API_ERROR_CODE.ALREADY_ACKNOWLEDGED) {
				void client.invalidateQueries({ queryKey: QUERY_KEY.ALERTS_OPEN });
			}
		},
	});
	const noteRequired = action === ACK_ACTION.FALSE_ALARM;
	const open = useCallback(
		(next: TAlert): void => {
			mutation.reset();
			setAction(ACK_ACTION.RADIO_CALL);
			setNote("");
			setAlert(next);
		},
		[mutation],
	);
	const submit = (): void => {
		if (alert === null) return;
		mutation.mutate({ id: alert.id, body: { action, note: note.trim() || null } });
	};
	return {
		alert,
		action,
		note,
		noteRequired,
		canSubmit: !mutation.isPending && (!noteRequired || note.trim().length > 0),
		saving: mutation.isPending,
		error: mutation.error,
		open,
		close: (): void => setAlert(null),
		setAction,
		setNote,
		submit,
	};
};
