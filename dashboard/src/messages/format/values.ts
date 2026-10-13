export const NOT_SET = "-";

export const fixed = (value: number | null, digits = 1): string =>
	value === null ? NOT_SET : value.toFixed(digits);

export const whole = (value: number | null): string =>
	value === null ? NOT_SET : String(Math.round(Math.abs(value)));
