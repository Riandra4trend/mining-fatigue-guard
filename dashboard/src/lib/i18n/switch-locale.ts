import { STORAGE_KEY, type TLocale } from "#/shared/app";

export const switchLocale = (locale: TLocale): void => {
	try {
		window.localStorage.setItem(STORAGE_KEY.LOCALE, locale);
	} catch {
		return;
	}
	window.location.reload();
};
