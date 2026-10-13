import { useState } from "react";

export type TActiveHour = {
	active: number | null;
	enter: (hour: number) => void;
	leave: () => void;
};

export const useActiveHour = (): TActiveHour => {
	const [active, setActive] = useState<number | null>(null);
	return {
		active,
		enter: (hour: number): void => setActive(hour),
		leave: (): void => setActive(null),
	};
};
