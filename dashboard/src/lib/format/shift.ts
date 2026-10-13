import { match } from "ts-pattern";
import { SHIFT, type TShift } from "#/shared/fleet";

const WIB_OFFSET_MS = 7 * 3600 * 1000;
const DAY_START_HOUR = 6;
const NIGHT_START_HOUR = 18;
const SHIFT_HOURS = 12;
const MS_PER_HOUR = 3600 * 1000;
const MS_PER_DAY = 24 * MS_PER_HOUR;

export type TShiftNow = { shift: TShift; hour: number; total: number; day: string };

const isoDay = (wibMs: number): string => new Date(wibMs).toISOString().slice(0, 10);

export const shiftAt = (now: Date): TShiftNow => {
	const wib = now.getTime() + WIB_OFFSET_MS;
	const hourOfDay = new Date(wib).getUTCHours();
	const midnight = wib - (wib % MS_PER_DAY);
	const isDay = hourOfDay >= DAY_START_HOUR && hourOfDay < NIGHT_START_HOUR;
	const startMs = match({ isDay, evening: hourOfDay >= NIGHT_START_HOUR })
		.with({ isDay: true }, () => midnight + DAY_START_HOUR * MS_PER_HOUR)
		.with({ evening: true }, () => midnight + NIGHT_START_HOUR * MS_PER_HOUR)
		.otherwise(() => midnight - MS_PER_DAY + NIGHT_START_HOUR * MS_PER_HOUR);
	return {
		shift: isDay ? SHIFT.DAY : SHIFT.NIGHT,
		hour: Math.min(SHIFT_HOURS, Math.floor((wib - startMs) / MS_PER_HOUR) + 1),
		total: SHIFT_HOURS,
		day: isoDay(startMs),
	};
};
