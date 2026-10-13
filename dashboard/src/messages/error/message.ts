import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { ERROR_MESSAGE_EN } from "./en";
import { ERROR_MESSAGE_ID } from "./id";

export const ERROR_MESSAGE = pick<TCopy<typeof ERROR_MESSAGE_EN>>({
	[LOCALE.EN]: ERROR_MESSAGE_EN,
	[LOCALE.ID]: ERROR_MESSAGE_ID,
});
