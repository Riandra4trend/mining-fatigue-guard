import { API_ERROR_CODE } from "#/shared/api";

export const ERROR_MESSAGE_EN = {
	CODE: {
		[API_ERROR_CODE.NETWORK]:
			"The control-room server cannot be reached. Showing the last data received.",
		[API_ERROR_CODE.INVALID_RESPONSE]: "The server sent an answer this screen cannot read.",
		[API_ERROR_CODE.UNAUTHENTICATED]: "Your session has ended. Sign in again.",
		[API_ERROR_CODE.VALIDATION]: "Some fields are missing or invalid.",
		[API_ERROR_CODE.NOT_FOUND]: "This item no longer exists.",
		[API_ERROR_CODE.ALREADY_ACKNOWLEDGED]:
			"Another supervisor has already acknowledged this alarm.",
		[API_ERROR_CODE.NOT_ACKNOWLEDGEABLE]:
			"This entry is recorded for review and needs no acknowledgement.",
		[API_ERROR_CODE.NOT_SHELVABLE]:
			"This alarm cannot be shelved: it can mean a person or a truck is in danger.",
		[API_ERROR_CODE.ALREADY_SHELVED]: "This alarm is already shelved for this truck.",
		[API_ERROR_CODE.SHELF_ENDED]: "This shelf has already ended.",
		[API_ERROR_CODE.INTERNAL]: "Something went wrong on the server.",
	},
	GENERIC: "Something went wrong.",
	RETRY: "Try again",
	PAGE_NOT_FOUND: "This page does not exist.",
	reference: (requestId: string): string => `Reference ${requestId}`,
} as const;
