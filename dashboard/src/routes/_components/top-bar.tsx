import { LogOut } from "lucide-react";
import type { FC, ReactElement } from "react";
import { LocaleSwitch } from "#/components/locale-switch";
import { shiftAt } from "#/lib/format/shift";
import { formatClock } from "#/lib/format/time";
import { cx } from "#/lib/ui/classes";
import { APP_MESSAGE } from "#/messages";
import { ASSET, GLOBAL_CLASS } from "#/shared/app";
import { useLiveStatus } from "../_hooks/live-status";
import { useNow } from "../_hooks/use-now";
import styles from "./app-shell.module.css";
import { LiveIndicator } from "./live-indicator";

type TTopBarProps = {
	siteName: string | undefined;
	supervisor: string | undefined;
	onSignOut: () => void;
};

export const TopBar: FC<TTopBarProps> = (props): ReactElement => {
	const now = useNow();
	const shift = shiftAt(now);
	const status = useLiveStatus();
	return (
		<header className={styles.top}>
			<div className={styles.brand}>
				<img src={ASSET.LOGO} alt="" className={styles.logo} />
				<div className={styles.brandText}>
					<p className={styles.product}>{APP_MESSAGE.PRODUCT_NAME}</p>
					<p className={styles.site}>{props.siteName ?? APP_MESSAGE.PRODUCT_TAGLINE}</p>
				</div>
			</div>
			<span className={styles.synthetic}>{APP_MESSAGE.SYNTHETIC_NOTICE}</span>
			<div className={styles.topRight}>
				<div className={styles.shift}>
					<span>{APP_MESSAGE.SHIFT[shift.shift]}</span>
					<span className={cx(styles.muted, GLOBAL_CLASS.NUM)}>
						{APP_MESSAGE.hourOfShift(shift.hour, shift.total)}
					</span>
				</div>
				<p className={cx(styles.clock, GLOBAL_CLASS.NUM)}>
					{formatClock(now)} <span className={styles.muted}>{APP_MESSAGE.SITE_TIME}</span>
				</p>
				<LiveIndicator status={status} />
				<LocaleSwitch />
				<div className={styles.user}>
					<span className={styles.muted}>{APP_MESSAGE.SIGNED_IN_AS}</span>
					<span>{props.supervisor}</span>
				</div>
				<button
					type="button"
					className={styles.signOut}
					onClick={props.onSignOut}
					title={APP_MESSAGE.SIGN_OUT}
				>
					<LogOut aria-hidden="true" />
					<span className={GLOBAL_CLASS.HIDDEN}>{APP_MESSAGE.SIGN_OUT}</span>
				</button>
			</div>
		</header>
	);
};
