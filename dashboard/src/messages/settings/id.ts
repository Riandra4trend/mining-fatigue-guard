import { SNAPSHOT_POLICY } from "#/shared/fleet";
import type { TCopy } from "../locale";
import type { SETTINGS_MESSAGE_EN } from "./en";

export const SETTINGS_MESSAGE_ID = {
	TITLE: "Ambang batas",
	SUBTITLE: "Konfigurasi berversi yang dikirim ke setiap agen kabin",
	VERSION: "Versi",
	SET_BY: "Diatur oleh",
	RUNNING: "Dipakai oleh",
	FATIGUE: "Kelelahan dan distraksi",
	ALARM: "Waktu alarm",
	COMPLIANCE: "Aturan mengemudi",
	SNAPSHOT_POLICY: "Kebijakan cuplikan",
	SNAPSHOT: {
		[SNAPSHOT_POLICY.OFF]: "Mati, tidak ada gambar keluar dari kabin",
		[SNAPSHOT_POLICY.BLURRED]: "Diperkecil dan wajah diburamkan",
		[SNAPSHOT_POLICY.EVIDENCE]: "Bukti, tidak diburamkan",
	},
	NOTE: "Setiap kabin melaporkan versi yang dipakainya lewat sinyal hidup. Baseline operator tetap terkunci selama shift apa pun yang diubah di sini.",
	EDIT: "Ubah ambang batas",
	SAVE: "Simpan sebagai versi baru",
	SAVING: "Menyimpan",
	CANCEL: "Batal",
	FIELD_INVALID: "Di luar rentang yang diizinkan",
	GROUP_INVALID:
		"Ada nilai di kelompok ini yang saling bertentangan, misalnya batas reda lebih tinggi dari batas pemicu.",
	EDIT_NOTE:
		"Menyimpan akan membuat versi baru. Kabin mengambilnya saat pengecekan berikutnya, dalam satu menit, tanpa kehilangan apa yang sudah terdeteksi.",
	RUNNING_HINT: "kabin yang melapor memakai versi ini",
	running: (onVersion: number, reporting: number): string => `${onVersion} dari ${reporting}`,
	savedAs: (version: number): string => `Disimpan sebagai versi ${version}`,
} as const satisfies TCopy<typeof SETTINGS_MESSAGE_EN>;
