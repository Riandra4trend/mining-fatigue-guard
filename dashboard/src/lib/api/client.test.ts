import { afterEach, describe, expect, it, vi } from "vitest";
import { API_ERROR_CODE } from "#/shared/api";
import { api } from "./client";
import { EApiError } from "./errors";

const envelope = {
	error: { code: "already_acknowledged", message: "x", details: null, request_id: "req-42" },
};

afterEach((): void => {
	vi.unstubAllGlobals();
});

describe("api client", (): void => {
	it("turns the error envelope into an EApiError with the code and request id", async (): Promise<void> => {
		vi.stubGlobal(
			"fetch",
			vi.fn(async (): Promise<Response> => new Response(JSON.stringify(envelope), { status: 409 })),
		);
		const failure = await api
			.post("/api/v1/alerts/1/acknowledge", {})
			.catch((error: unknown) => error);
		expect(failure).toBeInstanceOf(EApiError);
		expect(failure).toMatchObject({
			code: API_ERROR_CODE.ALREADY_ACKNOWLEDGED,
			requestId: "req-42",
			status: 409,
		});
	});

	it("reports an unreachable server as a network error", async (): Promise<void> => {
		vi.stubGlobal(
			"fetch",
			vi.fn(async (): Promise<Response> => {
				throw new TypeError("offline");
			}),
		);
		await expect(api.get("/api/v1/trucks")).rejects.toMatchObject({ code: API_ERROR_CODE.NETWORK });
	});

	it("adds query parameters and skips undefined ones", async (): Promise<void> => {
		const fetchMock = vi.fn(
			async (_input: RequestInfo | URL): Promise<Response> => new Response("[]", { status: 200 }),
		);
		vi.stubGlobal("fetch", fetchMock);
		await api.get("/api/v1/reports/shift", { shift: "night", day: undefined });
		expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/reports/shift?shift=night");
	});
});
