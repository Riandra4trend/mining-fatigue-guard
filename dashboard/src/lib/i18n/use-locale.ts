import { ACTIVE_LOCALE } from "#/messages/locale";
import type { TLocale } from "#/shared/app";
import { switchLocale } from "./switch-locale";

export type TLocaleState = { active: TLocale; choose: (locale: TLocale) => void };

export const useLocale = (): TLocaleState => ({
	active: ACTIVE_LOCALE,
	choose: (locale: TLocale): void => {
		if (locale !== ACTIVE_LOCALE) switchLocale(locale);
	},
});
