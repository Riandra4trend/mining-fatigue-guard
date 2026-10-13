import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { LIVE_MESSAGE_EN } from "./en";
import { LIVE_MESSAGE_ID } from "./id";

export const LIVE_MESSAGE = pick<TCopy<typeof LIVE_MESSAGE_EN>>({
	[LOCALE.EN]: LIVE_MESSAGE_EN,
	[LOCALE.ID]: LIVE_MESSAGE_ID,
});
