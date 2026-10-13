import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { Panel } from "#/components/panel";
import type { TConfigDocument } from "#/lib/api/types";
import { SETTINGS_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import { SNAPSHOT_POLICY, type TSnapshotPolicy } from "#/shared/fleet";
import {
	THRESHOLD_GROUP,
	type TThresholdEditor,
	type TThresholdGroupKey,
} from "../_hooks/use-threshold-editor";
import styles from "./settings.module.css";
import { EditableGroup, ThresholdGroup } from "./threshold-group";

type TConfigGroupsProps = { document: TConfigDocument; editor: TThresholdEditor };

const POLICIES: TSnapshotPolicy[] = [
	SNAPSHOT_POLICY.OFF,
	SNAPSHOT_POLICY.BLURRED,
	SNAPSHOT_POLICY.EVIDENCE,
];
const POLICY_ID = "snapshot-policy";

type TGroupSlotProps = TConfigGroupsProps & { groupKey: TThresholdGroupKey; title: string };

const GroupSlot: FC<TGroupSlotProps> = (props): ReactElement =>
	props.editor.editing ? (
		<EditableGroup
			title={props.title}
			group={props.document[props.groupKey]}
			groupKey={props.groupKey}
			editor={props.editor}
		/>
	) : (
		<ThresholdGroup title={props.title} group={props.document[props.groupKey]} />
	);

export const ConfigGroups: FC<TConfigGroupsProps> = (props): ReactElement => (
	<div className={styles.groups}>
		<GroupSlot {...props} groupKey={THRESHOLD_GROUP.FATIGUE} title={SETTINGS_MESSAGE.FATIGUE} />
		<div className={styles.stack}>
			<GroupSlot {...props} groupKey={THRESHOLD_GROUP.ALARM} title={SETTINGS_MESSAGE.ALARM} />
			<GroupSlot
				{...props}
				groupKey={THRESHOLD_GROUP.COMPLIANCE}
				title={SETTINGS_MESSAGE.COMPLIANCE}
			/>
			{props.editor.editing ? (
				<Panel title={SETTINGS_MESSAGE.SNAPSHOT_POLICY}>
					<div className={styles.policyEdit}>
						<label htmlFor={POLICY_ID} className={GLOBAL_CLASS.HIDDEN}>
							{SETTINGS_MESSAGE.SNAPSHOT_POLICY}
						</label>
						<select
							id={POLICY_ID}
							className={styles.select}
							value={props.document.snapshot_policy}
							onChange={(event): void =>
								props.editor.setPolicy(event.target.value as TSnapshotPolicy)
							}
						>
							{A.map(POLICIES, (policy) => (
								<option key={policy} value={policy}>
									{SETTINGS_MESSAGE.SNAPSHOT[policy]}
								</option>
							))}
						</select>
					</div>
				</Panel>
			) : null}
		</div>
	</div>
);
