import { match } from "ts-pattern";
import { API_PATH } from "#/shared/api";
import { TIMING } from "#/shared/app";
import {
	LIVE_CLOSE_UNAUTHENTICATED,
	LIVE_STATUS,
	LIVE_TYPE,
	type TLiveStatus,
} from "#/shared/live";
import { LOG_EVENT, logger } from "../logger";

export type TLiveMessage = { type: string } & Record<string, unknown>;

export type TLiveHandlers = {
	onMessage: (message: TLiveMessage) => void;
	onStatus: (status: TLiveStatus) => void;
	onUnauthenticated: () => void;
};

const SECURE_PAGE = "https:";
const WS = "ws:";
const WSS = "wss:";

export const liveUrl = (location: Location): string =>
	`${location.protocol === SECURE_PAGE ? WSS : WS}//${location.host}${API_PATH.LIVE}`;

const parse = (raw: unknown): TLiveMessage | null => {
	try {
		const value = JSON.parse(String(raw)) as unknown;
		return typeof value === "object" && value !== null && "type" in value
			? (value as TLiveMessage)
			: null;
	} catch {
		return null;
	}
};

export const connectLive = (url: string, token: string, handlers: TLiveHandlers): (() => void) => {
	let socket: WebSocket | null = null;
	let retryMs: number = TIMING.RECONNECT_MIN_MS;
	let timer: ReturnType<typeof setTimeout> | null = null;
	let stopped = false;

	const open = (): void => {
		handlers.onStatus(
			retryMs === TIMING.RECONNECT_MIN_MS ? LIVE_STATUS.CONNECTING : LIVE_STATUS.RECONNECTING,
		);
		socket = new WebSocket(url);
		socket.onopen = (): void => socket?.send(JSON.stringify({ type: LIVE_TYPE.AUTH, token }));
		socket.onmessage = (event: MessageEvent): void => {
			const message = parse(event.data);
			if (message === null) {
				logger.warn(LOG_EVENT.LIVE_BAD_MESSAGE);
				return;
			}
			match(message.type)
				.with(LIVE_TYPE.READY, () => {
					retryMs = TIMING.RECONNECT_MIN_MS;
					handlers.onStatus(LIVE_STATUS.LIVE);
					logger.info(LOG_EVENT.LIVE_CONNECTED);
				})
				.with(LIVE_TYPE.PING, () => undefined)
				.otherwise(() => handlers.onMessage(message));
		};
		socket.onclose = (event: CloseEvent): void => {
			socket = null;
			if (stopped) return;
			if (event.code === LIVE_CLOSE_UNAUTHENTICATED) {
				handlers.onUnauthenticated();
				return;
			}
			logger.info(LOG_EVENT.LIVE_CLOSED, { code: event.code, retryMs });
			handlers.onStatus(LIVE_STATUS.RECONNECTING);
			timer = setTimeout(open, retryMs);
			retryMs = Math.min(retryMs * 2, TIMING.RECONNECT_MAX_MS);
		};
	};

	open();
	return (): void => {
		stopped = true;
		if (timer !== null) clearTimeout(timer);
		socket?.close();
	};
};
