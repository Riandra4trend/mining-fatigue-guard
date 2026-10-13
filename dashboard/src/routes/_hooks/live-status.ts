import { useSyncExternalStore } from "react";
import { LIVE_STATUS, type TLiveStatus } from "#/shared/live";

let current: TLiveStatus = LIVE_STATUS.CONNECTING;
const listeners = new Set<() => void>();

export const setLiveStatus = (status: TLiveStatus): void => {
	current = status;
	for (const listener of listeners) listener();
};

const subscribe = (listener: () => void): (() => void) => {
	listeners.add(listener);
	return (): void => {
		listeners.delete(listener);
	};
};

export const useLiveStatus = (): TLiveStatus => useSyncExternalStore(subscribe, () => current);
