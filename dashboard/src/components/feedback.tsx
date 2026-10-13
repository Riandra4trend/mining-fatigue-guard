import { A } from "@mobily/ts-belt";
import { CircleCheck, TriangleAlert } from "lucide-react";
import type { FC, ReactElement } from "react";
import { isApiError } from "#/lib/api/errors";
import { ERROR_MESSAGE } from "#/messages";
import styles from "./feedback.module.css";

type TEmptyProps = { title: string; body?: string };

export const EmptyState: FC<TEmptyProps> = (props): ReactElement => (
	<div className={styles.empty} role="status">
		<CircleCheck aria-hidden="true" className={styles.emptyIcon} />
		<p className={styles.emptyTitle}>{props.title}</p>
		{props.body ? <p className={styles.emptyBody}>{props.body}</p> : null}
	</div>
);

type TErrorProps = { error: unknown; onRetry?: () => void };

const CODE_COPY: Record<string, string> = ERROR_MESSAGE.CODE;

export const errorText = (error: unknown): string =>
	isApiError(error) ? (CODE_COPY[error.code] ?? ERROR_MESSAGE.GENERIC) : ERROR_MESSAGE.GENERIC;

export const ErrorState: FC<TErrorProps> = (props): ReactElement => {
	const reference = isApiError(props.error) ? props.error.requestId : null;
	return (
		<div className={styles.error} role="alert">
			<TriangleAlert aria-hidden="true" className={styles.errorIcon} />
			<p className={styles.errorText}>{errorText(props.error)}</p>
			{reference ? <p className={styles.reference}>{ERROR_MESSAGE.reference(reference)}</p> : null}
			{props.onRetry ? (
				<button type="button" className={styles.retry} onClick={props.onRetry}>
					{ERROR_MESSAGE.RETRY}
				</button>
			) : null}
		</div>
	);
};

type TSkeletonProps = { rows: number; height?: number };

const SKELETON_HEIGHT = 56;

export const Skeleton: FC<TSkeletonProps> = (props): ReactElement => (
	<div className={styles.skeleton} aria-busy="true">
		{A.makeWithIndex(props.rows, (index) => (
			<div key={index} className={styles.bar} style={{ height: props.height ?? SKELETON_HEIGHT }} />
		))}
	</div>
);
