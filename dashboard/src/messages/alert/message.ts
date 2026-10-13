import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { ALERT_MESSAGE_EN } from "./en";
import { ALERT_MESSAGE_ID } from "./id";

export const ALERT_MESSAGE = pick<TCopy<typeof ALERT_MESSAGE_EN>>({
	[LOCALE.EN]: ALERT_MESSAGE_EN,
	[LOCALE.ID]: ALERT_MESSAGE_ID,
});
