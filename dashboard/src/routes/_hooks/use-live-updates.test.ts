import { QueryClient } from "@tanstack/react-query";
import { describe, expect, it } from "vitest";
import type { TAlert, TTruck } from "#/lib/api/types";
import { ALERT_STATE } from "#/shared/alerts";
import { QUERY_KEY } from "#/shared/api";
import { OPERATOR_STATE } from "#/shared/fleet";
import { LIVE_TYPE } from "#/shared/live";
import { makeAlert, makeTruck } from "#/test/fixtures";
import { applyLiveMessage } from "./use-live-updates";

describe("applyLiveMessage", (): void => {
	it("upserts a pushed alert into the open queue and drops it once closed", (): void => {
		const client = new QueryClient();
		client.setQueryData<TAlert[]>(QUERY_KEY.ALERTS_OPEN, [makeAlert({ id: 1 })]);
		applyLiveMessage(client, {
			type: LIVE_TYPE.ALERT,
			alert: makeAlert({ id: 2, opened_at: "2026-10-13T14:00:00Z" }),
		});
		expect(client.getQueryData<TAlert[]>(QUERY_KEY.ALERTS_OPEN)?.map((alert) => alert.id)).toEqual([
			2, 1,
		]);
		applyLiveMessage(client, {
			type: LIVE_TYPE.ALERT,
			alert: makeAlert({
				id: 2,
				state: ALERT_STATE.CLOSED,
				acknowledged_at: "2026-10-13T14:01:00Z",
			}),
		});
		expect(client.getQueryData<TAlert[]>(QUERY_KEY.ALERTS_OPEN)?.map((alert) => alert.id)).toEqual([
			1,
		]);
	});

	it("replaces a truck with its pushed heartbeat state", (): void => {
		const client = new QueryClient();
		client.setQueryData<TTruck[]>(QUERY_KEY.TRUCKS, [
			makeTruck(),
			makeTruck({ truck_id: "HT-102" }),
		]);
		applyLiveMessage(client, {
			type: LIVE_TYPE.TRUCK,
			truck: makeTruck({ state: OPERATOR_STATE.ALARM }),
		});
		const trucks = client.getQueryData<TTruck[]>(QUERY_KEY.TRUCKS) ?? [];
		expect(trucks.map((truck) => truck.state)).toEqual([
			OPERATOR_STATE.ALARM,
			OPERATOR_STATE.NORMAL,
		]);
	});
});
