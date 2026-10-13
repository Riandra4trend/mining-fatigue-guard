import { A, G } from "@mobily/ts-belt";
import { LOCALE, LOCALES, STORAGE_KEY, type TLocale } from "#/shared/app";

const INDONESIAN_PREFIX = "id";

export type TCopy<T> = T extends string
	? string
	: T extends (...args: infer TArgs) => infer TResult
		? (...args: TArgs) => TResult
		: { readonly [TKey in keyof T]: TCopy<T[TKey]> };

const isLocale = (value: unknown): value is TLocale =>
	G.isString(value) && A.includes(LOCALES, value as TLocale);

const storedLocale = (): string | null => {
	try {
		return window.localStorage.getItem(STORAGE_KEY.LOCALE);
	} catch {
		return null;
	}
};

const browserLocale = (): TLocale =>
	typeof navigator !== "undefined" && navigator.language.toLowerCase().startsWith(INDONESIAN_PREFIX)
		? LOCALE.ID
		: LOCALE.EN;

export const readLocale = (): TLocale => {
	const stored = storedLocale();
	return isLocale(stored) ? stored : browserLocale();
};

export const ACTIVE_LOCALE: TLocale = readLocale();

export const pick = <T>(copies: Record<TLocale, T>): T => copies[ACTIVE_LOCALE];
