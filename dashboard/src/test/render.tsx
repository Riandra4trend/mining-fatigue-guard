import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
	createMemoryHistory,
	createRootRoute,
	createRouter,
	RouterProvider,
} from "@tanstack/react-router";
import { type RenderResult, render } from "@testing-library/react";
import type { ReactElement } from "react";

export const renderInApp = (ui: ReactElement): RenderResult => {
	const router = createRouter({
		routeTree: createRootRoute({ component: (): ReactElement => ui }),
		history: createMemoryHistory(),
	});
	return render(
		<QueryClientProvider client={new QueryClient()}>
			<RouterProvider router={router} />
		</QueryClientProvider>,
	);
};
