import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { REPORT_MESSAGE_EN } from "./en";
import { REPORT_MESSAGE_ID } from "./id";

export const REPORT_MESSAGE = pick<TCopy<typeof REPORT_MESSAGE_EN>>({
	[LOCALE.EN]: REPORT_MESSAGE_EN,
	[LOCALE.ID]: REPORT_MESSAGE_ID,
});
