import { A, D } from "@mobily/ts-belt";
import { describe, expect, it } from "vitest";
import tokensCss from "./tokens.css?raw";

const TOKEN = /--(color-[a-z-]+):\s*(#[0-9a-f]{6})\s*;/g;
const AA_TEXT = 4.5;
const LINEAR_KNEE = 0.04045;
const SRGB = { DIVISOR: 12.92, OFFSET: 0.055, SCALE: 1.055, GAMMA: 2.4 } as const;
const WEIGHTS = [0.2126, 0.7152, 0.0722] as const;
const FLARE = 0.05;
const HEX_CHANNELS = [1, 3, 5] as const;
const HEX_BASE = 16;
const CHANNEL_MAX = 255;

const tokens = D.fromPairs([
	...A.map([...tokensCss.matchAll(TOKEN)], (found) => [found[1] ?? "", found[2] ?? ""] as const),
]);

const channel = (hex: string, start: number): number => {
	const value = Number.parseInt(hex.slice(start, start + 2), HEX_BASE) / CHANNEL_MAX;
	return value <= LINEAR_KNEE
		? value / SRGB.DIVISOR
		: ((value + SRGB.OFFSET) / SRGB.SCALE) ** SRGB.GAMMA;
};

const luminance = (hex: string): number =>
	A.reduceWithIndex(
		HEX_CHANNELS,
		0,
		(sum, start, index) => sum + (WEIGHTS[index] ?? 0) * channel(hex, start),
	);

const contrast = (first: string, second: string): number => {
	const [light, dark] = A.sort([luminance(first), luminance(second)], (a, b) => b - a);
	return ((light ?? 0) + FLARE) / ((dark ?? 0) + FLARE);
};

describe("control room tokens", (): void => {
	it("use the brief's palette", (): void => {
		expect(tokens).toMatchObject({
			"color-bg": "#0b1117",
			"color-surface": "#111a22",
			"color-border": "#22303c",
			"color-text": "#e6edf3",
			"color-muted": "#8b9bab",
			"color-critical": "#ff4d4f",
			"color-warning": "#ffb020",
			"color-normal": "#2ecc71",
			"color-info": "#22d3ee",
		});
	});

	it.each(["color-bg", "color-surface", "color-surface-raised"])(
		"keep text and every status colour at WCAG AA or better on %s",
		(background): void => {
			const ground = tokens[background] ?? "";
			A.forEach(
				[
					"color-text",
					"color-muted",
					"color-critical",
					"color-warning",
					"color-normal",
					"color-info",
				],
				(foreground) =>
					expect(contrast(tokens[foreground] ?? "", ground)).toBeGreaterThanOrEqual(AA_TEXT),
			);
		},
	);

	it("give dark text on every status fill enough contrast for badges", (): void => {
		A.forEach(["color-critical", "color-warning", "color-normal", "color-info"], (fill) =>
			expect(contrast(tokens["color-on-status"] ?? "", tokens[fill] ?? "")).toBeGreaterThanOrEqual(
				AA_TEXT,
			),
		);
	});
});
