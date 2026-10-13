import { A, G } from "@mobily/ts-belt";

type TClassName = string | false | null | undefined;

const CLASS_SEPARATOR = " ";

export const cx = (...names: TClassName[]): string =>
	A.join(
		A.filter(names, (name): name is string => G.isString(name) && name.length > 0),
		CLASS_SEPARATOR,
	);
