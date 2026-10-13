import type { TCopy } from "../locale";
import type { HEALTH_MESSAGE_EN } from "./en";

export const HEALTH_MESSAGE_ID = {
	TITLE: "Status sistem",
	DASHBOARD: "Dasbor",
	CENTRAL: "API pusat",
	STATUS: "Status",
	VERSION: "Versi",
	DATABASE: "Basis data",
	DASHBOARDS: "Dasbor terhubung",
	UNREACHABLE: "Tidak terjangkau",
	OK: "OK",
} as const satisfies TCopy<typeof HEALTH_MESSAGE_EN>;
