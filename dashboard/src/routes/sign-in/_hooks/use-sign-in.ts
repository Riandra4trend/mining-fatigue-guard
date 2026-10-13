import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { api } from "#/lib/api/client";
import type { TSession } from "#/lib/api/types";
import { saveToken } from "#/lib/auth/token-store";
import { API_PATH } from "#/shared/api";
import { ROUTE } from "#/shared/app";

export type TSignIn = {
	code: string;
	checking: boolean;
	failed: boolean;
	setCode: (code: string) => void;
	submit: () => void;
};

export const useSignIn = (): TSignIn => {
	const navigate = useNavigate();
	const [code, setCode] = useState("");
	const [checking, setChecking] = useState(false);
	const [failed, setFailed] = useState(false);
	const submit = (): void => {
		const token = code.trim();
		if (token.length === 0) return;
		setChecking(true);
		setFailed(false);
		api
			.getWithToken<TSession>(API_PATH.SESSION, token)
			.then((): void => {
				saveToken(token);
				void navigate({ to: ROUTE.LIVE });
			})
			.catch((): void => setFailed(true))
			.finally((): void => setChecking(false));
	};
	return { code, checking, failed, setCode, submit };
};
