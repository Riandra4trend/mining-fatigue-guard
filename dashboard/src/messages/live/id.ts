import type { TCopy } from "../locale";
import type { LIVE_MESSAGE_EN } from "./en";

export const LIVE_MESSAGE_ID = {
	QUEUE_TITLE: "Antrean alarm",
	QUEUE_SUBTITLE: "Belum dikonfirmasi dulu, lalu prioritas, lalu waktu tunggu",
	QUEUE_EMPTY_TITLE: "Tidak ada alarm terbuka",
	QUEUE_EMPTY_BODY: "Semua alarm sudah dikonfirmasi dan reda.",
	MAP_TITLE: "Peta pit",
	MAP_LABEL: "Peta pit dengan zona dan posisi unit",
	TRUCKS_TITLE: "Unit",
	LEGEND_NORMAL: "Normal",
	LEGEND_CAUTION: "Waspada",
	LEGEND_ALARM: "Alarm",
	LEGEND_UNKNOWN: "Tanpa sinyal",
	LEGEND_NO_STOP: "Zona larangan berhenti",
	NORTH: "U",
	SCALE: "200 m",
	waiting: (count: number): string => `${count} belum dikonfirmasi`,
} as const satisfies TCopy<typeof LIVE_MESSAGE_EN>;
