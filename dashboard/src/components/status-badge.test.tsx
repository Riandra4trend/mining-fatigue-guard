import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { GLOBAL_CLASS } from "#/shared/app";
import { STATUS_TONE } from "#/shared/severity";
import { StatusBadge } from "./status-badge";

describe("StatusBadge", (): void => {
	it("pairs a shape with a text label so status never relies on colour alone", (): void => {
		const { container } = render(<StatusBadge tone={STATUS_TONE.CRITICAL} label="Critical" />);
		expect(screen.getByText("Critical")).toBeInTheDocument();
		expect(container.querySelector("svg path")).not.toBeNull();
		expect(container.firstElementChild?.classList.contains(GLOBAL_CLASS.BLINK)).toBe(false);
	});

	it("blinks only when asked to", (): void => {
		const { container } = render(
			<StatusBadge tone={STATUS_TONE.CRITICAL} label="Critical" blinking filled />,
		);
		expect(container.firstElementChild?.classList.contains(GLOBAL_CLASS.BLINK)).toBe(true);
	});
});
