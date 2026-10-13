import { describe, expect, it } from "vitest";
import { FLEET_MESSAGE, FORMAT_MESSAGE } from "#/messages";
import { makeTruck } from "#/test/fixtures";
import { truckZone } from "./where";

describe("truckZone", (): void => {
	it("names the zone, says haul road between zones and nothing without a position", (): void => {
		const names = { "ramp-r1": "Ramp R1" };
		expect(truckZone(makeTruck({ zone_id: "ramp-r1" }), names)).toBe("Ramp R1");
		expect(truckZone(makeTruck({ zone_id: null }), names)).toBe(FLEET_MESSAGE.HAUL_ROAD);
		expect(truckZone(makeTruck({ zone_id: null, x: null, y: null }), names)).toBe(
			FORMAT_MESSAGE.NOT_SET,
		);
	});
});
