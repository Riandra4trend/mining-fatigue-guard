import { LOCALE } from "#/shared/app";
import { pick, type TCopy } from "../locale";
import { THRESHOLD_LABEL_EN } from "./fields-en";
import { THRESHOLD_LABEL_ID } from "./fields-id";

export const THRESHOLD_LABEL = pick<TCopy<typeof THRESHOLD_LABEL_EN>>({
	[LOCALE.EN]: THRESHOLD_LABEL_EN,
	[LOCALE.ID]: THRESHOLD_LABEL_ID,
});
