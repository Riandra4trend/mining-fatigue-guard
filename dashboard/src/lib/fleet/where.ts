import { match, P } from "ts-pattern";
import { FLEET_MESSAGE, FORMAT_MESSAGE } from "#/messages";
import type { TTruck } from "../api/types";

export const truckZone = (truck: TTruck, zoneNames: Record<string, string>): string =>
	match(truck)
		.with({ zone_id: P.string }, (located) => zoneNames[located.zone_id] ?? located.zone_id)
		.with({ x: P.nullish }, () => FORMAT_MESSAGE.NOT_SET)
		.otherwise(() => FLEET_MESSAGE.HAUL_ROAD);
