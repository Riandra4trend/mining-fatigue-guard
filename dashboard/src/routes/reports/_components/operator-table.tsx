import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import type { TOperatorRow } from "#/lib/api/types";
import { cx } from "#/lib/ui/classes";
import { FORMAT_MESSAGE, REPORT_MESSAGE } from "#/messages";
import { GLOBAL_CLASS } from "#/shared/app";
import pages from "../../_components/pages.module.css";

type TOperatorTableProps = { rows: TOperatorRow[] };

export const OperatorTable: FC<TOperatorTableProps> = (props): ReactElement => (
	<table className={pages.table}>
		<thead>
			<tr>
				<th scope="col">{REPORT_MESSAGE.COLUMN_OPERATOR}</th>
				<th scope="col">{REPORT_MESSAGE.COLUMN_TRUCKS}</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_ALERTS}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_CRITICAL}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_MICROSLEEPS}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_EYES_OFF_ROAD}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_PHONE}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_FATIGUE}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_OVERSPEED}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_HARSH}
				</th>
				<th scope="col" className={pages.right}>
					{REPORT_MESSAGE.COLUMN_PEAK}
				</th>
			</tr>
		</thead>
		<tbody>
			{A.map(props.rows, (row) => (
				<tr key={row.operator_id}>
					<th scope="row">
						<span className={pages.strong}>{row.operator_name ?? row.operator_id}</span>
						<div className={pages.muted}>{row.operator_id}</div>
					</th>
					<td>{A.join(row.trucks, FORMAT_MESSAGE.LIST_SEPARATOR)}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.alerts}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.critical}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.microsleeps}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.eyes_off_road}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.phone_use}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.fatigue_cautions}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.overspeed}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>{row.harsh_events}</td>
					<td className={cx(pages.right, GLOBAL_CLASS.NUM)}>
						{row.peak_hour === null ? FORMAT_MESSAGE.NOT_SET : REPORT_MESSAGE.hour(row.peak_hour)}
					</td>
				</tr>
			))}
		</tbody>
	</table>
);
