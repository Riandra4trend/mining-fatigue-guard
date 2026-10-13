import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook } from "@testing-library/react";
import type { ReactElement, ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { ACK_ACTION } from "#/shared/alerts";
import { makeAlert } from "#/test/fixtures";
import { useAcknowledge } from "./use-acknowledge";

type TWrapperProps = { children: ReactNode };

const wrapper = (props: TWrapperProps): ReactElement => (
	<QueryClientProvider client={new QueryClient()}>{props.children}</QueryClientProvider>
);

describe("useAcknowledge", (): void => {
	it("requires a note before a false alarm can be submitted", (): void => {
		const { result } = renderHook(() => useAcknowledge(), { wrapper });
		act((): void => result.current.open(makeAlert()));
		expect(result.current.canSubmit).toBe(true);
		act((): void => result.current.setAction(ACK_ACTION.FALSE_ALARM));
		expect(result.current.noteRequired).toBe(true);
		expect(result.current.canSubmit).toBe(false);
		act((): void => result.current.setNote("Mirror check at the dump"));
		expect(result.current.canSubmit).toBe(true);
	});

	it("starts every dialog from a radio call with an empty note", (): void => {
		const { result } = renderHook(() => useAcknowledge(), { wrapper });
		act((): void => result.current.open(makeAlert({ id: 1 })));
		act((): void => result.current.setNote("leftover"));
		act((): void => result.current.open(makeAlert({ id: 2 })));
		expect(result.current.action).toBe(ACK_ACTION.RADIO_CALL);
		expect(result.current.note).toBe("");
		expect(result.current.alert?.id).toBe(2);
	});
});
