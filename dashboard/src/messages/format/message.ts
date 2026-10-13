import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { FORMAT_MESSAGE_EN } from "./en";
import { FORMAT_MESSAGE_ID } from "./id";

export const FORMAT_MESSAGE = pick<TCopy<typeof FORMAT_MESSAGE_EN>>({
	[LOCALE.EN]: FORMAT_MESSAGE_EN,
	[LOCALE.ID]: FORMAT_MESSAGE_ID,
});
