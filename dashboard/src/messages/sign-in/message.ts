import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { SIGN_IN_MESSAGE_EN } from "./en";
import { SIGN_IN_MESSAGE_ID } from "./id";

export const SIGN_IN_MESSAGE = pick<TCopy<typeof SIGN_IN_MESSAGE_EN>>({
	[LOCALE.EN]: SIGN_IN_MESSAGE_EN,
	[LOCALE.ID]: SIGN_IN_MESSAGE_ID,
});
