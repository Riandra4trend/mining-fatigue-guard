import { QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { makeQueryClient } from "#/lib/query/client";
import { ACTIVE_LOCALE } from "#/messages/locale";
import { router } from "./router";
import "./styles/base.css";

const ROOT_ID = "root";
const container = document.getElementById(ROOT_ID);
document.documentElement.lang = ACTIVE_LOCALE;

if (container !== null) {
	createRoot(container).render(
		<StrictMode>
			<QueryClientProvider client={makeQueryClient()}>
				<RouterProvider router={router} />
			</QueryClientProvider>
		</StrictMode>,
	);
}
