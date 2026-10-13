import { keepPreviousData, type UseQueryResult, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "#/lib/api/client";
import type { TShiftReport } from "#/lib/api/types";
import { shiftAt } from "#/lib/format/shift";
import { API_PATH, QUERY_KEY } from "#/shared/api";
import { TIMING } from "#/shared/app";
import type { TShift } from "#/shared/fleet";

export type TShiftChoice = { shift: TShift; day: string };

export type TShiftReportState = {
	choice: TShiftChoice;
	setShift: (shift: TShift) => void;
	setDay: (day: string) => void;
	report: UseQueryResult<TShiftReport>;
};

export const useShiftReport = (): TShiftReportState => {
	const [choice, setChoice] = useState<TShiftChoice>(() => {
		const current = shiftAt(new Date());
		return { shift: current.shift, day: current.day };
	});
	const report = useQuery({
		queryKey: [...QUERY_KEY.REPORT, choice.shift, choice.day],
		queryFn: () => api.get<TShiftReport>(API_PATH.REPORT, { shift: choice.shift, day: choice.day }),
		placeholderData: keepPreviousData,
		refetchInterval: TIMING.REFETCH_MS,
	});
	return {
		choice,
		setShift: (shift: TShift): void => setChoice((current) => ({ ...current, shift })),
		setDay: (day: string): void => setChoice((current) => ({ ...current, day })),
		report,
	};
};
