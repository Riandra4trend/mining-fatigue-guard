import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useLocale } from "#/lib/i18n/use-locale";
import { cx } from "#/lib/ui/classes";
import { APP_MESSAGE } from "#/messages";
import { GLOBAL_CLASS, LOCALES } from "#/shared/app";
import styles from "./locale-switch.module.css";

export const LocaleSwitch: FC = (): ReactElement => {
	const locale = useLocale();
	return (
		<fieldset className={styles.switch}>
			<legend className={GLOBAL_CLASS.HIDDEN}>{APP_MESSAGE.LANGUAGE}</legend>
			{A.map(LOCALES, (option) => (
				<button
					key={option}
					type="button"
					lang={option}
					title={APP_MESSAGE.LANGUAGE_NAME[option]}
					aria-label={APP_MESSAGE.LANGUAGE_NAME[option]}
					aria-pressed={option === locale.active}
					className={cx(styles.option, option === locale.active && styles.active)}
					onClick={(): void => locale.choose(option)}
				>
					{APP_MESSAGE.LANGUAGE_SHORT[option]}
				</button>
			))}
		</fieldset>
	);
};
