import { CALIBRATION, CONNECTIVITY, OPERATOR_STATE } from "#/shared/fleet";
import type { TCopy } from "../locale";
import type { FLEET_MESSAGE_EN } from "./en";

export const FLEET_MESSAGE_ID = {
	TITLE: "Armada",
	SUBTITLE: "Agen kabin, sinyal hidup dan antrean kiriman",
	STATE: {
		[OPERATOR_STATE.CALIBRATING]: "Kalibrasi",
		[OPERATOR_STATE.NORMAL]: "Normal",
		[OPERATOR_STATE.CAUTION]: "Waspada",
		[OPERATOR_STATE.ALARM]: "Alarm",
		[OPERATOR_STATE.UNKNOWN]: "Tidak diketahui",
	},
	CONNECTIVITY: {
		[CONNECTIVITY.ONLINE]: "Terhubung",
		[CONNECTIVITY.DELAYED]: "Tertunda",
		[CONNECTIVITY.OFFLINE]: "Tanpa sinyal",
	},
	CALIBRATION: {
		[CALIBRATION.PENDING]: "Kalibrasi",
		[CALIBRATION.CALIBRATED]: "Terkalibrasi",
		[CALIBRATION.SUSPECT]: "Ditandai",
	},
	COLUMN_TRUCK: "Unit",
	COLUMN_OPERATOR: "Operator",
	COLUMN_STATE: "Status",
	COLUMN_LINK: "Koneksi",
	COLUMN_SPEED: "Kecepatan",
	COLUMN_ZONE: "Zona",
	COLUMN_PERCLOS: "PERCLOS",
	COLUMN_CALIBRATION: "Baseline",
	COLUMN_OUTBOX: "Antrean kirim",
	COLUMN_CONFIG: "Konfigurasi",
	COLUMN_AGENT: "Agen",
	COLUMN_ALERTS: "Alarm terbuka",
	COLUMN_HEARTBEAT: "Sinyal terakhir",
	OUTDATED: "usang",
	NO_OPERATOR: "Tanpa operator",
	HAUL_ROAD: "Jalan angkut",
	SUMMARY_ONLINE: "Melapor",
	SUMMARY_ATTENTION: "Perlu perhatian",
	SUMMARY_BACKLOG: "Kejadian menunggu di kabin",
	SUMMARY_SILENT: "Tanpa sinyal",
	pending: (count: number): string => `${count} menunggu`,
	shelved: (count: number): string => `+${count} ditunda`,
	version: (version: number): string => `v${version}`,
	markerLabel: (truckId: string, state: string, speed: string): string =>
		`${truckId}, ${state}, ${speed}`,
} as const satisfies TCopy<typeof FLEET_MESSAGE_EN>;
