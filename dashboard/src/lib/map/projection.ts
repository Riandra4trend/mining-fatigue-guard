import { A } from "@mobily/ts-belt";
import type { TPoint } from "../api/types";

export type TViewBox = { minX: number; maxY: number; width: number; height: number };

export const viewBoxOf = (bounds: [TPoint, TPoint]): TViewBox => {
	const [[minX, minY], [maxX, maxY]] = bounds;
	return { minX, maxY, width: maxX - minX, height: maxY - minY };
};

export const viewBoxAttribute = (box: TViewBox): string => `0 0 ${box.width} ${box.height}`;

export const toSvg = (point: TPoint, box: TViewBox): TPoint => [
	point[0] - box.minX,
	box.maxY - point[1],
];

export const pointsAttribute = (points: TPoint[], box: TViewBox): string =>
	A.map(points, (point) => toSvg(point, box).join(",")).join(" ");

export const centroid = (points: TPoint[]): TPoint => {
	const sum = A.reduce(
		points,
		[0, 0] as TPoint,
		(acc, point) => [acc[0] + point[0], acc[1] + point[1]] as TPoint,
	);
	return [sum[0] / Math.max(1, points.length), sum[1] / Math.max(1, points.length)];
};
