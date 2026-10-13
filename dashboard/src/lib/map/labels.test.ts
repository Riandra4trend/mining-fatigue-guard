import { A } from "@mobily/ts-belt";
import { match } from "ts-pattern";
import { describe, expect, it } from "vitest";
import { LABEL_SIZE, placeLabels, TEXT_ANCHOR, type TLabelPlacement } from "./labels";

type TBox = { x0: number; x1: number; y0: number; y1: number };

const boxOf = (placement: TLabelPlacement, text: string): TBox => {
	const width = text.length * LABEL_SIZE.FONT * LABEL_SIZE.CHAR_WIDTH;
	const x0 = match(placement.anchor)
		.with(TEXT_ANCHOR.START, () => placement.x)
		.with(TEXT_ANCHOR.END, () => placement.x - width)
		.with(TEXT_ANCHOR.MIDDLE, () => placement.x - width / 2)
		.exhaustive();
	const top = placement.y - LABEL_SIZE.FONT * (0.5 + LABEL_SIZE.BASELINE);
	return { x0, x1: x0 + width, y0: top, y1: top + LABEL_SIZE.FONT };
};

const overlap = (a: TBox, b: TBox): boolean =>
	a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;

describe("placeLabels", (): void => {
	it("puts a lone truck's label to the right of its marker", (): void => {
		const [label] = placeLabels([{ id: "HT-101", at: [500, 300], text: "HT-101" }]);
		expect(label?.anchor).toBe(TEXT_ANCHOR.START);
		expect(label?.x).toBeGreaterThan(500 + LABEL_SIZE.MARKER);
	});

	it("keeps the labels of trucks parked side by side apart", (): void => {
		const inputs = [
			{ id: "HT-102", at: [400, 200] as [number, number], text: "HT-102" },
			{ id: "HT-104", at: [410, 205] as [number, number], text: "HT-104" },
			{ id: "HT-106", at: [395, 215] as [number, number], text: "HT-106" },
		];
		const placed = placeLabels(inputs);
		expect(placed).toHaveLength(3);
		const boxes = A.map(placed, (placement) => boxOf(placement, "HT-10X"));
		expect(overlap(boxes[0] as TBox, boxes[1] as TBox)).toBe(false);
		expect(overlap(boxes[0] as TBox, boxes[2] as TBox)).toBe(false);
		expect(overlap(boxes[1] as TBox, boxes[2] as TBox)).toBe(false);
	});

	it("moves a label off a zone name or speed sign it would cover", (): void => {
		const sign = { x0: 520, y0: 280, x1: 640, y1: 320 };
		const [label] = placeLabels([{ id: "HT-104", at: [500, 300], text: "HT-104" }], [sign]);
		expect(label).toBeDefined();
		expect(overlap(boxOf(label as TLabelPlacement, "HT-104"), sign)).toBe(false);
	});

	it("still places a label where every position is taken, on the least crowded side", (): void => {
		const around = { x0: 300, y0: 100, x1: 700, y1: 500 };
		const placed = placeLabels([{ id: "HT-105", at: [500, 300], text: "HT-105" }], [around]);
		expect(placed).toHaveLength(1);
	});
});
