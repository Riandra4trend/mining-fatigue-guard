import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { FLEET_MESSAGE_EN } from "./en";
import { FLEET_MESSAGE_ID } from "./id";

export const FLEET_MESSAGE = pick<TCopy<typeof FLEET_MESSAGE_EN>>({
	[LOCALE.EN]: FLEET_MESSAGE_EN,
	[LOCALE.ID]: FLEET_MESSAGE_ID,
});
