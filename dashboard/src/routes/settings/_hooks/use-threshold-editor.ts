import { A, D } from "@mobily/ts-belt";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "#/lib/api/client";
import { isApiError } from "#/lib/api/errors";
import type { TConfig, TConfigDocument, TThresholdGroup } from "#/lib/api/types";
import { API_PATH, QUERY_KEY } from "#/shared/api";
import type { TSnapshotPolicy } from "#/shared/fleet";

export const THRESHOLD_GROUP = {
	FATIGUE: "fatigue",
	ALARM: "alarm",
	COMPLIANCE: "compliance",
} as const;
export type TThresholdGroupKey = (typeof THRESHOLD_GROUP)[keyof typeof THRESHOLD_GROUP];

const BODY = "body";
const LOC_SEPARATOR = ".";

export type TThresholdEditor = {
	editing: boolean;
	draft: TConfigDocument | null;
	saving: boolean;
	error: unknown;
	savedVersion: number | null;
	start: (document: TConfigDocument) => void;
	cancel: () => void;
	setValue: (group: TThresholdGroupKey, key: string, value: number) => void;
	setPolicy: (policy: TSnapshotPolicy) => void;
	save: () => void;
	invalid: (group: TThresholdGroupKey, key?: string) => boolean;
};

const errorPaths = (error: unknown): string[] =>
	isApiError(error) ? [...A.map(error.fields, (field) => field.loc)] : [];

export const useThresholdEditor = (): TThresholdEditor => {
	const client = useQueryClient();
	const [draft, setDraft] = useState<TConfigDocument | null>(null);
	const mutation = useMutation({
		mutationFn: (document: TConfigDocument): Promise<TConfig> =>
			api.put<TConfig>(API_PATH.CONFIG, document),
		onSuccess: (saved: TConfig): void => {
			client.setQueryData<TConfig>(QUERY_KEY.CONFIG, saved);
			setDraft(null);
		},
	});
	const paths = errorPaths(mutation.error);
	const updateGroup = (group: TThresholdGroupKey, key: string, value: number): void =>
		setDraft((current) =>
			current === null
				? current
				: D.set(current, group, D.set(current[group] as TThresholdGroup, key, value)),
		);
	return {
		editing: draft !== null,
		draft,
		saving: mutation.isPending,
		error: mutation.error,
		savedVersion: mutation.data?.version ?? null,
		start: (document: TConfigDocument): void => {
			mutation.reset();
			setDraft(document);
		},
		cancel: (): void => setDraft(null),
		setValue: updateGroup,
		setPolicy: (policy: TSnapshotPolicy): void =>
			setDraft((current) => (current === null ? current : { ...current, snapshot_policy: policy })),
		save: (): void => {
			if (draft !== null) mutation.mutate(draft);
		},
		invalid: (group: TThresholdGroupKey, key?: string): boolean =>
			A.some(paths, (path) =>
				key === undefined
					? path === A.join([BODY, group], LOC_SEPARATOR)
					: path === A.join([BODY, group, key], LOC_SEPARATOR),
			),
	};
};
