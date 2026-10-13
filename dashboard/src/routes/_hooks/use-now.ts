import { useEffect, useState } from "react";
import { TIMING } from "#/shared/app";

export const useNow = (): Date => {
	const [now, setNow] = useState<Date>(() => new Date());
	useEffect((): (() => void) => {
		const timer = setInterval((): void => setNow(new Date()), TIMING.CLOCK_TICK_MS);
		return (): void => clearInterval(timer);
	}, []);
	return now;
};
