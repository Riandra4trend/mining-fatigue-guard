import { A, D, G } from "@mobily/ts-belt";
import { afterEach, describe, expect, it } from "vitest";
import { LOCALE, STORAGE_KEY } from "#/shared/app";
import { ALERT_MESSAGE_EN } from "./alert/en";
import { ALERT_MESSAGE_ID } from "./alert/id";
import { APP_MESSAGE_EN } from "./app/en";
import { APP_MESSAGE_ID } from "./app/id";
import { ERROR_MESSAGE_EN } from "./error/en";
import { ERROR_MESSAGE_ID } from "./error/id";
import { FLEET_MESSAGE_EN } from "./fleet/en";
import { FLEET_MESSAGE_ID } from "./fleet/id";
import { FORMAT_MESSAGE_EN } from "./format/en";
import { FORMAT_MESSAGE_ID } from "./format/id";
import { HEALTH_MESSAGE_EN } from "./health/en";
import { HEALTH_MESSAGE_ID } from "./health/id";
import { LIVE_MESSAGE_EN } from "./live/en";
import { LIVE_MESSAGE_ID } from "./live/id";
import { readLocale } from "./locale";
import { REPORT_MESSAGE_EN } from "./report/en";
import { REPORT_MESSAGE_ID } from "./report/id";
import { SETTINGS_MESSAGE_EN } from "./settings/en";
import { THRESHOLD_LABEL_EN } from "./settings/fields-en";
import { THRESHOLD_LABEL_ID } from "./settings/fields-id";
import { SETTINGS_MESSAGE_ID } from "./settings/id";
import { SIGN_IN_MESSAGE_EN } from "./sign-in/en";
import { SIGN_IN_MESSAGE_ID } from "./sign-in/id";

type TLeaf = [string, unknown];

const KEY_SEPARATOR = ".";
const UNKNOWN_LOCALE = "fr";

const leaves = (value: unknown, path = ""): TLeaf[] =>
	G.isObject(value)
		? [
				...A.flat(
					A.map(D.toPairs(value as Record<string, unknown>), ([key, child]) =>
						leaves(child, path === "" ? key : `${path}${KEY_SEPARATOR}${key}`),
					),
				),
			]
		: [[path, value]];

const shape = (copy: unknown): string[] => [
	...A.sort(
		A.map(leaves(copy), ([key, value]) => `${key}:${typeof value}`),
		(left, right) => left.localeCompare(right),
	),
];

const blanks = (english: unknown, indonesian: unknown): string[] => {
	const source = D.fromPairs(leaves(english));
	return [
		...A.filterMap(leaves(indonesian), ([key, value]) =>
			G.isString(value) && value.trim() === "" && source[key] !== "" ? key : undefined,
		),
	];
};

const PAIRS: [unknown, unknown][] = [
	[ALERT_MESSAGE_EN, ALERT_MESSAGE_ID],
	[APP_MESSAGE_EN, APP_MESSAGE_ID],
	[ERROR_MESSAGE_EN, ERROR_MESSAGE_ID],
	[FLEET_MESSAGE_EN, FLEET_MESSAGE_ID],
	[FORMAT_MESSAGE_EN, FORMAT_MESSAGE_ID],
	[HEALTH_MESSAGE_EN, HEALTH_MESSAGE_ID],
	[LIVE_MESSAGE_EN, LIVE_MESSAGE_ID],
	[REPORT_MESSAGE_EN, REPORT_MESSAGE_ID],
	[SETTINGS_MESSAGE_EN, SETTINGS_MESSAGE_ID],
	[SIGN_IN_MESSAGE_EN, SIGN_IN_MESSAGE_ID],
	[THRESHOLD_LABEL_EN, THRESHOLD_LABEL_ID],
];

afterEach((): void => {
	window.localStorage.clear();
});

describe("Indonesian copy", (): void => {
	it.each(PAIRS)(
		"matches the English keys and kinds of value, with nothing left blank",
		(en, id): void => {
			expect(shape(id)).toEqual(shape(en));
			expect(blanks(en, id)).toEqual([]);
		},
	);

	it("follows the saved language and falls back to English", (): void => {
		expect(readLocale()).toBe(LOCALE.EN);
		window.localStorage.setItem(STORAGE_KEY.LOCALE, LOCALE.ID);
		expect(readLocale()).toBe(LOCALE.ID);
		window.localStorage.setItem(STORAGE_KEY.LOCALE, UNKNOWN_LOCALE);
		expect(readLocale()).toBe(LOCALE.EN);
	});
});
