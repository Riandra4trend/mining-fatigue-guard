import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { HEALTH_MESSAGE_EN } from "./en";
import { HEALTH_MESSAGE_ID } from "./id";

export const HEALTH_MESSAGE = pick<TCopy<typeof HEALTH_MESSAGE_EN>>({
	[LOCALE.EN]: HEALTH_MESSAGE_EN,
	[LOCALE.ID]: HEALTH_MESSAGE_ID,
});
