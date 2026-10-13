import { type RefObject, useEffect, useRef } from "react";

const CLOSE_EVENT = "close";

export const useDialog = (
	open: boolean,
	onClose: () => void,
): RefObject<HTMLDialogElement | null> => {
	const ref = useRef<HTMLDialogElement | null>(null);
	useEffect((): void => {
		const dialog = ref.current;
		if (dialog === null) return;
		if (open && !dialog.open) dialog.showModal?.();
		if (!open && dialog.open) dialog.close?.();
	}, [open]);
	useEffect((): (() => void) => {
		const dialog = ref.current;
		const handle = (): void => onClose();
		dialog?.addEventListener(CLOSE_EVENT, handle);
		return (): void => dialog?.removeEventListener(CLOSE_EVENT, handle);
	}, [onClose]);
	return ref;
};
