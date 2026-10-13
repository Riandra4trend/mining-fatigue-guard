import { ACK_ACTION, ALERT_STATE, EVENT_KIND } from "#/shared/alerts";
import { SEVERITY } from "#/shared/severity";
import { fixed, NOT_SET, whole } from "../format/values";
import type { TCopy } from "../locale";
import { ALERT_DETAIL_ID } from "./detail-id";
import type { ALERT_MESSAGE_EN } from "./en";

export const ALERT_MESSAGE_ID = {
	SEVERITY: {
		[SEVERITY.CRITICAL]: "Kritis",
		[SEVERITY.WARNING]: "Peringatan",
		[SEVERITY.INFO]: "Info",
	},
	KIND: {
		[EVENT_KIND.MICROSLEEP]: "Microsleep",
		[EVENT_KIND.HEAD_NOD]: "Kepala tertunduk",
		[EVENT_KIND.EYES_OFF_ROAD]: "Mata tidak ke jalan",
		[EVENT_KIND.PHONE_USE]: "Memakai ponsel",
		[EVENT_KIND.PERCLOS_HIGH]: "Mata makin sering terpejam (PERCLOS)",
		[EVENT_KIND.SLOW_BLINKS]: "Kedipan lambat",
		[EVENT_KIND.FREQUENT_YAWNING]: "Sering menguap",
		[EVENT_KIND.FACE_NOT_VISIBLE]: "Operator tidak terlihat",
		[EVENT_KIND.OVERSPEED]: "Melebihi batas kecepatan zona",
		[EVENT_KIND.NO_STOP_ZONE_STOP]: "Berhenti di zona larangan berhenti",
		[EVENT_KIND.HARSH_BRAKING]: "Pengereman mendadak",
		[EVENT_KIND.HARSH_ACCELERATION]: "Akselerasi mendadak",
		[EVENT_KIND.CALIBRATION_SUSPECT]: "Kalibrasi ditandai",
	},
	STATE: {
		[ALERT_STATE.ACTIVE_UNACKNOWLEDGED]: "Belum dikonfirmasi",
		[ALERT_STATE.CLEARED_UNACKNOWLEDGED]: "Sudah reda, belum dikonfirmasi",
		[ALERT_STATE.ACTIVE_ACKNOWLEDGED]: "Dikonfirmasi",
		[ALERT_STATE.CLOSED]: "Ditutup",
		[ALERT_STATE.ADVISORY]: "Hanya dicatat",
	},
	GUIDANCE: {
		[EVENT_KIND.MICROSLEEP]:
			"Panggil operator lewat radio sekarang. Jika tidak ada jawaban yang jelas, minta unit berhenti di area aman terdekat dan kirim operator pengganti.",
		[EVENT_KIND.HEAD_NOD]:
			"Kepala tertunduk saat mata terpejam. Panggil operator sekarang dan rencanakan berhenti di area aman terdekat.",
		[EVENT_KIND.EYES_OFF_ROAD]:
			"Panggil operator dan minta pandangan tetap ke jalan. Periksa apakah ada ponsel atau layar yang bermasalah.",
		[EVENT_KIND.PHONE_USE]:
			"Panggil operator dan minta ponsel disimpan. Jika terulang, hentikan unit di area aman terdekat dan bicarakan langsung.",
		[EVENT_KIND.PERCLOS_HIGH]:
			"Mata makin sering terpejam. Rencanakan istirahat atau ganti operator di titik aman berikutnya.",
		[EVENT_KIND.SLOW_BLINKS]: "Tanda awal kantuk, dicatat untuk evaluasi shift.",
		[EVENT_KIND.FREQUENT_YAWNING]: "Tanda awal kantuk, dicatat untuk evaluasi shift.",
		[EVENT_KIND.FACE_NOT_VISIBLE]:
			"Kamera kabin tidak melihat operator. Panggil operator; anggap unit tidak terpantau sampai wajah terlihat lagi.",
		[EVENT_KIND.OVERSPEED]: "Panggil operator dan ingatkan batas kecepatan di zona ini.",
		[EVENT_KIND.NO_STOP_ZONE_STOP]:
			"Unit berhenti di tempat yang dilarang. Panggil operator; jika tidak ada jawaban, kirim kendaraan ringan terdekat dan tahan lalu lintas.",
		[EVENT_KIND.HARSH_BRAKING]: "Dicatat untuk pembinaan. Tidak perlu tindakan sekarang.",
		[EVENT_KIND.HARSH_ACCELERATION]: "Dicatat untuk pembinaan. Tidak perlu tindakan sekarang.",
		[EVENT_KIND.CALIBRATION_SUSPECT]:
			"Mata operator tampak kurang terbuka dibanding biasanya saat login. Baseline tersimpan yang dipakai.",
	},
	ACTION: {
		[ACK_ACTION.RADIO_CALL]: "Panggil radio",
		[ACK_ACTION.STOP_TRUCK]: "Hentikan unit",
		[ACK_ACTION.OPERATOR_SWAP]: "Ganti operator",
		[ACK_ACTION.FALSE_ALARM]: "Alarm palsu",
	},
	ACTION_HINT: {
		[ACK_ACTION.RADIO_CALL]: "Sudah bicara dengan operator",
		[ACK_ACTION.STOP_TRUCK]: "Unit diminta berhenti dengan aman",
		[ACK_ACTION.OPERATOR_SWAP]: "Operator pengganti sudah diatur",
		[ACK_ACTION.FALSE_ALARM]: "Tidak ada masalah, catat apa yang terlihat",
	},
	ACKNOWLEDGE: "Konfirmasi",
	SEPARATOR: " · ",
	ACKNOWLEDGE_TITLE: "Konfirmasi alarm",
	ACKNOWLEDGING: "Menyimpan",
	CANCEL: "Batal",
	ACTION_LEGEND: "Tindakan yang diambil",
	NOTE_LABEL: "Catatan",
	NOTE_OPTIONAL: "Opsional",
	NOTE_REQUIRED: "Wajib untuk alarm palsu",
	NOTE_PLACEHOLDER: "Apa yang terlihat atau dilakukan",
	RESPONSE: "Tanggapan yang disarankan",
	REALARMED: "Alarm ulang",
	CLEARED: "Sudah reda",
	OPENED: "Dibuka",
	BACK_TO_LIVE: "Kembali ke pantauan",
	SUMMARY: {
		eyesClosed: (seconds: number | null): string => `Mata terpejam ${fixed(seconds)} dtk`,
		headDrop: (pitch: number | null): string => `Kepala turun ${whole(pitch)}° saat mata terpejam`,
		lookingAway: (seconds: number | null): string =>
			`Pandangan lepas dari jalan ${fixed(seconds)} dtk`,
		phoneUse: (seconds: number | null): string =>
			seconds === null || seconds <= 0
				? "Ponsel di tangan saat mengemudi"
				: `Ponsel di tangan ${fixed(seconds)} dtk saat mengemudi`,
		perclos: (share: number | null): string =>
			`Mata terpejam ${share === null ? NOT_SET : Math.round(share * 100)} % dalam semenit terakhir`,
		faceMissing: (seconds: number | null): string =>
			`Wajah tidak terlihat ${fixed(seconds, 0)} dtk`,
		overspeed: (speed: number | null, limit: number | null): string =>
			`${whole(speed)} km/jam di zona ${whole(limit)} km/jam`,
		stopped: (seconds: number | null): string => `Berhenti ${fixed(seconds, 0)} dtk`,
		peakG: (g: number | null): string => `Puncak ${fixed(g, 2)} g`,
		slowBlinks: (count: number | null): string => `${whole(count)} kedipan lambat dalam semenit`,
		yawns: (count: number | null): string => `${whole(count)} kali menguap dalam sepuluh menit`,
	},
	repeats: (count: number): string => `${count} kali`,
	lateBy: (minutes: number): string => `Terkirim terlambat ${minutes} mnt`,
	...ALERT_DETAIL_ID,
} as const satisfies TCopy<typeof ALERT_MESSAGE_EN>;
