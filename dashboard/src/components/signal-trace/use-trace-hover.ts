import { type PointerEvent, useState } from "react";
import { nearestIndex } from "#/lib/charts/trace";
import { FRAME, type TTraceLayout } from "./layout";

export type TTraceHover = {
	index: number | null;
	onPointerMove: (event: PointerEvent<SVGSVGElement>) => void;
	onPointerLeave: () => void;
};

export const useTraceHover = (layout: TTraceLayout): TTraceHover => {
	const [index, setIndex] = useState<number | null>(null);
	const onPointerMove = (event: PointerEvent<SVGSVGElement>): void => {
		const box = event.currentTarget.getBoundingClientRect();
		const svgX = ((event.clientX - box.left) / Math.max(1, box.width)) * FRAME.WIDTH;
		setIndex(nearestIndex(layout.points, layout.tFromX(svgX)));
	};
	return { index, onPointerMove, onPointerLeave: (): void => setIndex(null) };
};
