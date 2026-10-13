import type { FC, ReactElement } from "react";
import { LocaleSwitch } from "#/components/locale-switch";
import { APP_MESSAGE, SIGN_IN_MESSAGE } from "#/messages";
import { ASSET } from "#/shared/app";
import { useSignIn } from "../_hooks/use-sign-in";
import styles from "./sign-in.module.css";

const CODE_ID = "access-code";

export const SignInPage: FC = (): ReactElement => {
	const form = useSignIn();
	return (
		<main className={styles.page}>
			<form
				className={styles.card}
				onSubmit={(event): void => {
					event.preventDefault();
					form.submit();
				}}
			>
				<div className={styles.brand}>
					<img src={ASSET.LOGO} alt="" className={styles.logo} />
					<div>
						<p className={styles.product}>{APP_MESSAGE.PRODUCT_NAME}</p>
						<p className={styles.muted}>{APP_MESSAGE.PRODUCT_TAGLINE}</p>
					</div>
					<div className={styles.locale}>
						<LocaleSwitch />
					</div>
				</div>
				<h1 className={styles.title}>{SIGN_IN_MESSAGE.TITLE}</h1>
				<p className={styles.muted}>{SIGN_IN_MESSAGE.BODY}</p>
				<label htmlFor={CODE_ID} className={styles.label}>
					{SIGN_IN_MESSAGE.CODE_LABEL}
				</label>
				<input
					id={CODE_ID}
					className={styles.input}
					type="password"
					autoComplete="current-password"
					value={form.code}
					onChange={(event): void => form.setCode(event.target.value)}
					aria-invalid={form.failed}
				/>
				{form.failed ? (
					<p className={styles.error} role="alert">
						{SIGN_IN_MESSAGE.INVALID}
					</p>
				) : null}
				<button type="submit" className={styles.submit} disabled={form.checking}>
					{form.checking ? SIGN_IN_MESSAGE.CHECKING : SIGN_IN_MESSAGE.SUBMIT}
				</button>
				<p className={styles.hint}>{SIGN_IN_MESSAGE.DEMO_HINT}</p>
			</form>
		</main>
	);
};
