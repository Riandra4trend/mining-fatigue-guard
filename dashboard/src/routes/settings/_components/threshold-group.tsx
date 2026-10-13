import { A, D } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { Panel } from "#/components/panel";
import type { TThresholdGroup } from "#/lib/api/types";
import { inputUnit, inputValue, storedValue, thresholdRows } from "#/lib/settings/thresholds";
import { cx } from "#/lib/ui/classes";
import { SETTINGS_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import type { TThresholdEditor, TThresholdGroupKey } from "../_hooks/use-threshold-editor";
import styles from "./settings.module.css";

type TGroupProps = { title: string; group: TThresholdGroup };

export const ThresholdGroup: FC<TGroupProps> = (props): ReactElement => (
	<Panel title={props.title}>
		<dl className={styles.list}>
			{A.map(thresholdRows(props.group), (row) => (
				<div key={row.key}>
					<dt>{row.label}</dt>
					<dd className={GLOBAL_CLASS.NUM}>{row.value}</dd>
				</div>
			))}
		</dl>
	</Panel>
);

type TEditableGroupProps = TGroupProps & { groupKey: TThresholdGroupKey; editor: TThresholdEditor };

const INPUT_STEP = "any";

export const EditableGroup: FC<TEditableGroupProps> = (props): ReactElement => (
	<Panel title={props.title}>
		{props.editor.invalid(props.groupKey) ? (
			<p className={styles.groupError} role="alert">
				{SETTINGS_MESSAGE.GROUP_INVALID}
			</p>
		) : null}
		<dl className={styles.list}>
			{A.map(thresholdRows(props.group), (row) => {
				const id = `${props.groupKey}-${row.key}`;
				const invalid = props.editor.invalid(props.groupKey, row.key);
				return (
					<div key={row.key} className={cx(invalid && styles.invalid)}>
						<dt>
							<label htmlFor={id}>{row.label}</label>
							{invalid ? (
								<span className={styles.fieldError}>{SETTINGS_MESSAGE.FIELD_INVALID}</span>
							) : null}
						</dt>
						<dd className={styles.edit}>
							<input
								id={id}
								type="number"
								step={INPUT_STEP}
								className={cx(styles.input, GLOBAL_CLASS.NUM)}
								aria-invalid={invalid}
								value={inputValue(row.key, D.getUnsafe(props.group, row.key))}
								onChange={(event): void =>
									props.editor.setValue(
										props.groupKey,
										row.key,
										storedValue(row.key, event.target.valueAsNumber),
									)
								}
							/>
							<span className={styles.unit}>{inputUnit(row.key)}</span>
						</dd>
					</div>
				);
			})}
		</dl>
	</Panel>
);
