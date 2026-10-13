import type { TCopy } from "../locale";
import type { SIGN_IN_MESSAGE_EN } from "./en";

export const SIGN_IN_MESSAGE_ID = {
	TITLE: "Masuk ke ruang kendali",
	BODY: "Masukkan kode akses yang diberikan untuk ruang kendali ini.",
	CODE_LABEL: "Kode akses",
	SUBMIT: "Masuk",
	CHECKING: "Memeriksa",
	INVALID: "Kode akses itu tidak diterima.",
	DEMO_HINT: "Versi demo dengan data sintetis. Kode akses demo ada di README.",
} as const satisfies TCopy<typeof SIGN_IN_MESSAGE_EN>;
