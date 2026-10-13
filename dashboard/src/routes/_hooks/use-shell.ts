import { waitingCount } from "#/lib/alerts/queue";
import type { TSession } from "#/lib/api/types";
import { useOpenAlerts } from "./use-live-data";
import { useLiveUpdates } from "./use-live-updates";
import { useSession } from "./use-session";

export type TShell = {
	session: TSession | undefined;
	waiting: number;
	signOut: () => void;
};

export const useShell = (): TShell => {
	const state = useSession();
	useLiveUpdates(state.signOut);
	const alerts = useOpenAlerts();
	return {
		session: state.session,
		waiting: waitingCount(alerts.data ?? []),
		signOut: state.signOut,
	};
};
