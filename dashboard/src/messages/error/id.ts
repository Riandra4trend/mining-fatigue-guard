import { API_ERROR_CODE } from "#/shared/api";
import type { TCopy } from "../locale";
import type { ERROR_MESSAGE_EN } from "./en";

export const ERROR_MESSAGE_ID = {
	CODE: {
		[API_ERROR_CODE.NETWORK]:
			"Server ruang kendali tidak dapat dihubungi. Menampilkan data terakhir yang diterima.",
		[API_ERROR_CODE.INVALID_RESPONSE]: "Server mengirim jawaban yang tidak dapat dibaca layar ini.",
		[API_ERROR_CODE.UNAUTHENTICATED]: "Sesi Anda sudah berakhir. Silakan masuk lagi.",
		[API_ERROR_CODE.VALIDATION]: "Ada isian yang kosong atau tidak valid.",
		[API_ERROR_CODE.NOT_FOUND]: "Data ini sudah tidak ada.",
		[API_ERROR_CODE.ALREADY_ACKNOWLEDGED]: "Alarm ini sudah dikonfirmasi oleh pengawas lain.",
		[API_ERROR_CODE.NOT_ACKNOWLEDGEABLE]:
			"Catatan ini hanya untuk evaluasi dan tidak perlu dikonfirmasi.",
		[API_ERROR_CODE.NOT_SHELVABLE]:
			"Alarm ini tidak bisa ditunda: bisa berarti ada orang atau unit dalam bahaya.",
		[API_ERROR_CODE.ALREADY_SHELVED]: "Alarm ini sudah ditunda untuk unit ini.",
		[API_ERROR_CODE.SHELF_ENDED]: "Penundaan ini sudah berakhir.",
		[API_ERROR_CODE.INTERNAL]: "Terjadi kesalahan di server.",
	},
	GENERIC: "Terjadi kesalahan.",
	RETRY: "Coba lagi",
	PAGE_NOT_FOUND: "Halaman ini tidak ada.",
	reference: (requestId: string): string => `Referensi ${requestId}`,
} as const satisfies TCopy<typeof ERROR_MESSAGE_EN>;
