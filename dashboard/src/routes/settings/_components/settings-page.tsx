import type { FC, ReactElement } from "react";
import { match, P } from "ts-pattern";
import { ErrorState, Skeleton } from "#/components/feedback";
import type { TConfig } from "#/lib/api/types";
import { formatClock, formatDate } from "#/lib/format/time";
import { cx } from "#/lib/ui/classes";
import { SETTINGS_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import pages from "../../_components/pages.module.css";
import { useConfig } from "../../_hooks/use-live-data";
import { type TThresholdEditor, useThresholdEditor } from "../_hooks/use-threshold-editor";
import { ConfigGroups } from "./config-groups";
import styles from "./settings.module.css";

type TConfigBodyProps = { config: TConfig; editor: TThresholdEditor };

const ConfigSummary: FC<TConfigBodyProps> = (props): ReactElement => (
	<div className={pages.kpis}>
		<div className={pages.kpi}>
			<p className={pages.kpiLabel}>{SETTINGS_MESSAGE.VERSION}</p>
			<p className={cx(pages.kpiValue, GLOBAL_CLASS.NUM)}>{props.config.version}</p>
		</div>
		<div className={pages.kpi}>
			<p className={pages.kpiLabel}>{SETTINGS_MESSAGE.SET_BY}</p>
			<p className={pages.kpiValue}>{props.config.created_by}</p>
			<p className={cx(pages.kpiHint, GLOBAL_CLASS.NUM)}>
				{formatDate(props.config.created_at)} {formatClock(props.config.created_at)}
			</p>
		</div>
		<div className={pages.kpi}>
			<p className={pages.kpiLabel}>{SETTINGS_MESSAGE.RUNNING}</p>
			<p className={cx(pages.kpiValue, GLOBAL_CLASS.NUM)}>
				{SETTINGS_MESSAGE.running(props.config.trucks_on_version, props.config.trucks_reporting)}
			</p>
			<p className={pages.kpiHint}>{SETTINGS_MESSAGE.RUNNING_HINT}</p>
		</div>
		<div className={pages.kpi}>
			<p className={pages.kpiLabel}>{SETTINGS_MESSAGE.SNAPSHOT_POLICY}</p>
			<p className={styles.policy}>
				{SETTINGS_MESSAGE.SNAPSHOT[props.config.document.snapshot_policy]}
			</p>
		</div>
	</div>
);

const ConfigBody: FC<TConfigBodyProps> = (props): ReactElement => (
	<>
		<ConfigSummary config={props.config} editor={props.editor} />
		<div className={styles.toolbar}>
			<p className={pages.muted}>
				{props.editor.editing ? SETTINGS_MESSAGE.EDIT_NOTE : SETTINGS_MESSAGE.NOTE}
			</p>
			{props.editor.editing ? (
				<div className={styles.toolbarButtons}>
					<button type="button" className={styles.secondary} onClick={props.editor.cancel}>
						{SETTINGS_MESSAGE.CANCEL}
					</button>
					<button
						type="button"
						className={styles.primary}
						disabled={props.editor.saving}
						onClick={props.editor.save}
					>
						{props.editor.saving ? SETTINGS_MESSAGE.SAVING : SETTINGS_MESSAGE.SAVE}
					</button>
				</div>
			) : (
				<button
					type="button"
					className={styles.secondary}
					onClick={(): void => props.editor.start(props.config.document)}
				>
					{SETTINGS_MESSAGE.EDIT}
				</button>
			)}
		</div>
		{props.editor.savedVersion !== null && !props.editor.editing ? (
			<p className={styles.saved} role="status">
				{SETTINGS_MESSAGE.savedAs(props.editor.savedVersion)}
			</p>
		) : null}
		<ConfigGroups document={props.editor.draft ?? props.config.document} editor={props.editor} />
	</>
);

export const SettingsPage: FC = (): ReactElement => {
	const config = useConfig();
	const editor = useThresholdEditor();
	return (
		<div className={pages.page}>
			<div className={pages.heading}>
				<div>
					<h1 className={pages.title}>{SETTINGS_MESSAGE.TITLE}</h1>
					<p className={pages.subtitle}>{SETTINGS_MESSAGE.SUBTITLE}</p>
				</div>
			</div>
			{match(config)
				.with({ data: P.nonNullable }, (query) => (
					<ConfigBody config={query.data} editor={editor} />
				))
				.with({ isError: true }, (query) => <ErrorState error={query.error} />)
				.otherwise(() => (
					<Skeleton rows={4} height={80} />
				))}
		</div>
	);
};
