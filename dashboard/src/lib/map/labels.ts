import { A } from "@mobily/ts-belt";
import type { TPoint } from "../api/types";

export const LABEL_SIZE = {
	FONT: 30,
	CHAR_WIDTH: 0.62,
	GAP: 8,
	MARKER: 20,
	BASELINE: 0.36,
} as const;

export const TEXT_ANCHOR = {
	START: "start",
	MIDDLE: "middle",
	END: "end",
} as const;
export type TTextAnchor = (typeof TEXT_ANCHOR)[keyof typeof TEXT_ANCHOR];

export type TLabelInput = { id: string; at: TPoint; text: string };
export type TLabelPlacement = { id: string; x: number; y: number; anchor: TTextAnchor };

export type TBox = { x0: number; y0: number; x1: number; y1: number };
type TCandidate = { box: TBox; placement: TLabelPlacement };

const overlaps = (a: TBox, b: TBox): boolean =>
	a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;

const markerBox = (at: TPoint): TBox => ({
	x0: at[0] - LABEL_SIZE.MARKER,
	y0: at[1] - LABEL_SIZE.MARKER,
	x1: at[0] + LABEL_SIZE.MARKER,
	y1: at[1] + LABEL_SIZE.MARKER,
});

const candidates = (input: TLabelInput): TCandidate[] => {
	const [x, y] = input.at;
	const width = input.text.length * LABEL_SIZE.FONT * LABEL_SIZE.CHAR_WIDTH;
	const half = LABEL_SIZE.FONT / 2;
	const reach = LABEL_SIZE.MARKER + LABEL_SIZE.GAP;
	const baseline = LABEL_SIZE.FONT * LABEL_SIZE.BASELINE;
	const make = (box: TBox, tx: number, ty: number, anchor: TTextAnchor): TCandidate => ({
		box,
		placement: { id: input.id, x: tx, y: ty, anchor },
	});
	const side = LABEL_SIZE.MARKER / 2;
	const above = { y0: y - reach - 2 * half, y1: y - reach, text: y - reach - half + baseline };
	const below = { y0: y + reach, y1: y + reach + 2 * half, text: y + reach + half + baseline };
	return [
		make(
			{ x0: x + reach, y0: y - half, x1: x + reach + width, y1: y + half },
			x + reach,
			y + baseline,
			TEXT_ANCHOR.START,
		),
		make(
			{ x0: x - reach - width, y0: y - half, x1: x - reach, y1: y + half },
			x - reach,
			y + baseline,
			TEXT_ANCHOR.END,
		),
		make(
			{ x0: x - width / 2, y0: y - reach - 2 * half, x1: x + width / 2, y1: y - reach },
			x,
			y - reach - half + baseline,
			TEXT_ANCHOR.MIDDLE,
		),
		make(
			{ x0: x - width / 2, y0: y + reach, x1: x + width / 2, y1: y + reach + 2 * half },
			x,
			y + reach + half + baseline,
			TEXT_ANCHOR.MIDDLE,
		),
		make(
			{ x0: x + side, y0: above.y0, x1: x + side + width, y1: above.y1 },
			x + side,
			above.text,
			TEXT_ANCHOR.START,
		),
		make(
			{ x0: x + side, y0: below.y0, x1: x + side + width, y1: below.y1 },
			x + side,
			below.text,
			TEXT_ANCHOR.START,
		),
		make(
			{ x0: x - side - width, y0: above.y0, x1: x - side, y1: above.y1 },
			x - side,
			above.text,
			TEXT_ANCHOR.END,
		),
		make(
			{ x0: x - side - width, y0: below.y0, x1: x - side, y1: below.y1 },
			x - side,
			below.text,
			TEXT_ANCHOR.END,
		),
	];
};

const clashes = (option: TCandidate, placed: TCandidate[], blocked: TBox[]): number =>
	A.length(A.filter(placed, (taken) => overlaps(taken.box, option.box))) +
	A.length(A.filter(blocked, (box) => overlaps(box, option.box)));

const leastCrowded = (
	options: TCandidate[],
	placed: TCandidate[],
	blocked: TBox[],
): TCandidate | undefined =>
	A.reduce(options, undefined as TCandidate | undefined, (best, option) =>
		best === undefined || clashes(option, placed, blocked) < clashes(best, placed, blocked)
			? option
			: best,
	);

export const placeLabels = (inputs: TLabelInput[], obstacles: TBox[] = []): TLabelPlacement[] => {
	const blocked = [...A.map(inputs, (input) => markerBox(input.at)), ...obstacles];
	const placed = A.reduce(inputs, [] as TCandidate[], (taken, input) => {
		const chosen = leastCrowded([...candidates(input)], taken, blocked);
		return chosen === undefined ? taken : [...taken, chosen];
	});
	return [...A.map(placed, (entry) => entry.placement)];
};
