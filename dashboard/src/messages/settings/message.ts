import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { SETTINGS_MESSAGE_EN } from "./en";
import { SETTINGS_MESSAGE_ID } from "./id";

export const SETTINGS_MESSAGE = pick<TCopy<typeof SETTINGS_MESSAGE_EN>>({
	[LOCALE.EN]: SETTINGS_MESSAGE_EN,
	[LOCALE.ID]: SETTINGS_MESSAGE_ID,
});
