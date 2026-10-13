import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { APP_MESSAGE_EN } from "./en";
import { APP_MESSAGE_ID } from "./id";

export const APP_MESSAGE = pick<TCopy<typeof APP_MESSAGE_EN>>({
	[LOCALE.EN]: APP_MESSAGE_EN,
	[LOCALE.ID]: APP_MESSAGE_ID,
});
