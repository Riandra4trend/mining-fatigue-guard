import {
	createRootRoute,
	createRoute,
	createRouter,
	Outlet,
	redirect,
} from "@tanstack/react-router";
import { readToken } from "#/lib/auth/token-store";
import { ROUTE } from "#/shared/app";
import { AppShell } from "./routes/_components/app-shell";
import { NotFound } from "./routes/_components/not-found";
import { AlertPage } from "./routes/alerts/_components/alert-page";
import { FleetPage } from "./routes/fleet/_components/fleet-page";
import { HealthPage } from "./routes/health/_components/health-page";
import { LivePage } from "./routes/live/_components/live-page";
import { ReportPage } from "./routes/reports/_components/report-page";
import { SettingsPage } from "./routes/settings/_components/settings-page";
import { SignInPage } from "./routes/sign-in/_components/sign-in-page";

const AUTHED_ID = "authed";

const rootRoute = createRootRoute({ component: Outlet, notFoundComponent: NotFound });

const signInRoute = createRoute({
	getParentRoute: () => rootRoute,
	path: ROUTE.SIGN_IN,
	component: SignInPage,
});
const healthRoute = createRoute({
	getParentRoute: () => rootRoute,
	path: ROUTE.STATUS,
	component: HealthPage,
});

const authedRoute = createRoute({
	getParentRoute: () => rootRoute,
	id: AUTHED_ID,
	component: AppShell,
	beforeLoad: (): void => {
		if (readToken() === null) throw redirect({ to: ROUTE.SIGN_IN });
	},
});

const homeRoute = createRoute({
	getParentRoute: () => authedRoute,
	path: ROUTE.HOME,
	beforeLoad: (): never => {
		throw redirect({ to: ROUTE.LIVE });
	},
});

const liveRoute = createRoute({
	getParentRoute: () => authedRoute,
	path: ROUTE.LIVE,
	component: LivePage,
});
const alertRoute = createRoute({
	getParentRoute: () => authedRoute,
	path: ROUTE.ALERT,
	component: AlertPage,
});
const fleetRoute = createRoute({
	getParentRoute: () => authedRoute,
	path: ROUTE.FLEET,
	component: FleetPage,
});
const reportsRoute = createRoute({
	getParentRoute: () => authedRoute,
	path: ROUTE.REPORTS,
	component: ReportPage,
});
const settingsRoute = createRoute({
	getParentRoute: () => authedRoute,
	path: ROUTE.SETTINGS,
	component: SettingsPage,
});

const routeTree = rootRoute.addChildren([
	signInRoute,
	healthRoute,
	authedRoute.addChildren([
		homeRoute,
		liveRoute,
		alertRoute,
		fleetRoute,
		reportsRoute,
		settingsRoute,
	]),
]);

export const router = createRouter({ routeTree, defaultPreload: "intent" });

declare module "@tanstack/react-router" {
	interface Register {
		router: typeof router;
	}
}
