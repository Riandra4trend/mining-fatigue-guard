import { A, D } from "@mobily/ts-belt";
import { match } from "ts-pattern";
import { BEARER, HEADER, HTTP_METHOD, JSON_TYPE } from "#/shared/api";
import { readToken } from "../auth/token-store";
import { LOG_EVENT, logger } from "../logger";
import { fromEnvelope, networkError } from "./errors";

type TMethod = (typeof HTTP_METHOD)[keyof typeof HTTP_METHOD];
type TQuery = Record<string, string | number | undefined>;

const withQuery = (path: string, query: TQuery): string => {
	const pairs = A.filter(D.toPairs(query), ([, value]) => value !== undefined);
	return match(A.isEmpty(pairs))
		.with(true, () => path)
		.otherwise(
			() =>
				`${path}?${new URLSearchParams([...A.map(pairs, ([key, value]) => [key, String(value)])]).toString()}`,
		);
};

const headers = (token: string | null, hasBody: boolean): Record<string, string> => ({
	...(token ? { [HEADER.AUTHORIZATION]: `${BEARER} ${token}` } : {}),
	...(hasBody ? { [HEADER.CONTENT_TYPE]: JSON_TYPE } : {}),
});

const parse = async (response: Response): Promise<unknown> => {
	const text = await response.text();
	return text ? (JSON.parse(text) as unknown) : null;
};

const request = async <T>(
	method: TMethod,
	path: string,
	body?: unknown,
	token = readToken(),
): Promise<T> => {
	let response: Response;
	try {
		response = await fetch(path, {
			method,
			headers: headers(token, body !== undefined),
			body: body === undefined ? undefined : JSON.stringify(body),
		});
	} catch {
		throw networkError();
	}
	const payload = await parse(response).catch((): null => null);
	if (!response.ok) {
		const error = fromEnvelope(response.status, payload, response.headers.get(HEADER.REQUEST_ID));
		logger.warn(LOG_EVENT.API_FAILED, {
			path,
			status: response.status,
			code: error.code,
			request: error.requestId,
		});
		throw error;
	}
	return payload as T;
};

export const api = {
	get: <T>(path: string, query: TQuery = {}): Promise<T> =>
		request<T>(HTTP_METHOD.GET, withQuery(path, query)),
	post: <T>(path: string, body: unknown): Promise<T> => request<T>(HTTP_METHOD.POST, path, body),
	put: <T>(path: string, body: unknown): Promise<T> => request<T>(HTTP_METHOD.PUT, path, body),
	getWithToken: <T>(path: string, token: string): Promise<T> =>
		request<T>(HTTP_METHOD.GET, path, undefined, token),
};
