import { STORAGE_KEY } from "#/shared/app";

export const readToken = (): string | null => {
	try {
		return window.sessionStorage.getItem(STORAGE_KEY.TOKEN);
	} catch {
		return null;
	}
};

export const saveToken = (token: string): void => {
	try {
		window.sessionStorage.setItem(STORAGE_KEY.TOKEN, token);
	} catch {
		return;
	}
};

export const clearToken = (): void => {
	try {
		window.sessionStorage.removeItem(STORAGE_KEY.TOKEN);
	} catch {
		return;
	}
};
