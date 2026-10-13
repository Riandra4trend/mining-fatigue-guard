import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ALERT_MESSAGE } from "#/messages";
import { ACK_ACTION, ALERT_STATE, EVENT_KIND } from "#/shared/alerts";
import { GLOBAL_CLASS } from "#/shared/app";
import { SEVERITY } from "#/shared/severity";
import { makeAlert } from "#/test/fixtures";
import { renderInApp } from "#/test/render";
import { AlertCard } from "./alert-card";

const NOW = new Date("2026-10-13T15:02:14Z");

describe("AlertCard", (): void => {
	it("shows an unacknowledged microsleep with its age, summary and a blinking badge", async (): Promise<void> => {
		const onAcknowledge = vi.fn();
		const alert = makeAlert({ occurrences: 3 });
		renderInApp(
			<AlertCard
				alert={alert}
				now={NOW}
				zoneName="Ramp R1"
				onAcknowledge={onAcknowledge}
				onShelve={vi.fn()}
			/>,
		);
		expect(await screen.findByText(ALERT_MESSAGE.KIND.microsleep)).toBeInTheDocument();
		expect(screen.getByText("2 min 14 s")).toBeInTheDocument();
		expect(screen.getByText("Eyes closed 1.8 s")).toBeInTheDocument();
		expect(screen.getByText(ALERT_MESSAGE.repeats(3))).toBeInTheDocument();
		expect(
			screen.getByText(ALERT_MESSAGE.SEVERITY.critical).closest("span.alarm-blink"),
		).not.toBeNull();
		expect(screen.queryByRole("button", { name: ALERT_MESSAGE.SHELVE })).toBeNull();
		await userEvent.click(screen.getByRole("button", { name: ALERT_MESSAGE.ACKNOWLEDGE }));
		expect(onAcknowledge).toHaveBeenCalledWith(alert);
	});

	it("offers shelving only for alarms the catalogue allows to shelve", async (): Promise<void> => {
		const onShelve = vi.fn();
		const alert = makeAlert({
			kind: EVENT_KIND.EYES_OFF_ROAD,
			severity: SEVERITY.WARNING,
			shelvable: true,
			metrics: { off_road_s: 2.4 },
		});
		renderInApp(
			<AlertCard
				alert={alert}
				now={NOW}
				zoneName={null}
				onAcknowledge={vi.fn()}
				onShelve={onShelve}
			/>,
		);
		await userEvent.click(await screen.findByRole("button", { name: ALERT_MESSAGE.SHELVE }));
		expect(onShelve).toHaveBeenCalledWith(alert);
		expect(screen.getByText(ALERT_MESSAGE.SEVERITY.warning).closest("span.alarm-blink")).toBeNull();
	});

	it("shows who acknowledged and stops blinking", async (): Promise<void> => {
		const alert = makeAlert({
			state: ALERT_STATE.ACTIVE_ACKNOWLEDGED,
			acknowledged_at: "2026-10-13T15:01:00Z",
			acknowledged_by: "Ana W.",
			ack_action: ACK_ACTION.RADIO_CALL,
		});
		const { container } = renderInApp(
			<AlertCard
				alert={alert}
				now={NOW}
				zoneName={null}
				onAcknowledge={vi.fn()}
				onShelve={vi.fn()}
			/>,
		);
		expect(await screen.findByText(/Ana W\./)).toBeInTheDocument();
		expect(screen.queryByRole("button", { name: ALERT_MESSAGE.ACKNOWLEDGE })).toBeNull();
		expect(container.querySelector(`.${GLOBAL_CLASS.BLINK}`)).toBeNull();
	});
});
