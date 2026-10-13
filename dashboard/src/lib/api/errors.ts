import { A, G } from "@mobily/ts-belt";
import { API_ERROR_CODE, type TApiErrorCode } from "#/shared/api";

type TFieldError = { loc: string; msg: string };

export class EApiError extends Error {
	readonly code: TApiErrorCode | string;
	readonly status: number;
	readonly requestId: string | null;
	readonly fields: TFieldError[];

	constructor(
		code: TApiErrorCode | string,
		status: number,
		requestId: string | null,
		fields: TFieldError[],
	) {
		super(code);
		this.name = new.target.name;
		this.code = code;
		this.status = status;
		this.requestId = requestId;
		this.fields = fields;
	}
}

type TEnvelope = {
	error?: { code?: string; request_id?: string | null; details?: unknown };
};

const isFieldErrors = (details: unknown): details is TFieldError[] =>
	G.isArray(details) &&
	A.every(details, (item: unknown) => G.isObject(item) && "loc" in (item as object));

export const fromEnvelope = (
	status: number,
	body: unknown,
	headerRequestId: string | null,
): EApiError => {
	const envelope = (typeof body === "object" && body !== null ? body : {}) as TEnvelope;
	const code = envelope.error?.code ?? API_ERROR_CODE.INVALID_RESPONSE;
	const details = envelope.error?.details;
	return new EApiError(
		code,
		status,
		envelope.error?.request_id ?? headerRequestId,
		isFieldErrors(details) ? details : [],
	);
};

export const networkError = (): EApiError => new EApiError(API_ERROR_CODE.NETWORK, 0, null, []);

export const isApiError = (error: unknown): error is EApiError => error instanceof EApiError;
