import type { TCopy } from "../locale";
import type { FORMAT_MESSAGE_EN } from "./en";
import { NOT_SET } from "./values";

export const FORMAT_MESSAGE_ID = {
	NOT_SET,
	KMH: "km/jam",
	SECONDS: "dtk",
	MINUTES: "mnt",
	HOURS: "jam",
	PERCENT: "%",
	G: "g",
	DEGREES: "°",
	METRES: "m",
	PER_SECOND: "per dtk",
	SIGN_PLUS: "+",
	LIST_SEPARATOR: ", ",
	SIGN_NONE: "",
} as const satisfies TCopy<typeof FORMAT_MESSAGE_EN>;
