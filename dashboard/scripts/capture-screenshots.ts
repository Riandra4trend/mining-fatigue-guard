import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { type Browser, chromium, type Page } from "@playwright/test";

const BASE_URL = process.env.DASHBOARD_URL ?? "http://localhost:4173";
const TOKEN = process.env.SUPERVISOR_TOKEN ?? "demo-supervisor-ana";
const OUT_DIR =
	process.env.SCREENSHOT_DIR ?? fileURLToPath(new URL("../../docs/screenshots/", import.meta.url));
const CHANNEL = process.env.PLAYWRIGHT_CHANNEL;
const LOCALE = process.env.SCREENSHOT_LOCALE ?? "en";
const ONLY = process.env.SCREENSHOT_ONLY;
const VIEWPORT = {
	width: Number(process.env.SCREENSHOT_WIDTH ?? 1440),
	height: Number(process.env.SCREENSHOT_HEIGHT ?? 900),
};
const SETTLE_MS = 1500;
const TRACE_TIMEOUT_MS = 8000;
const LOCALE_KEY = "fatigue-guard.locale";
const BROWSER_LOCALE: Record<string, string> = { en: "en-GB", id: "id-ID" };

const ROUTES = {
	SIGN_IN: "/sign-in",
	LIVE: "/live",
	REPORTS: "/reports",
	FLEET: "/fleet",
} as const;

const SELECTOR = {
	CODE: "#access-code",
	SUBMIT: "button[type=submit]",
	QUEUE_CARD: "article",
	CRITICAL_CARD: "article:has(.alarm-blink)",
	BUTTON: "button",
	LINK: "a",
	DIALOG: "dialog[open]",
	TRACE: "dialog[open] figure svg",
	CHART: "figure svg",
	MAP: "svg[role=img]",
} as const;

const NO_TRACED_ALARM = "No unacknowledged critical alarm with a signal trace is in the queue";

type TShot = { file: string; prepare: (page: Page) => Promise<void> };
type TStorageEntry = { key: string; value: string };

const chosen = { card: 0 };

const settle = async (page: Page): Promise<void> => {
	await page.waitForLoadState("networkidle");
	await page.waitForTimeout(SETTLE_MS);
};

const signIn = async (page: Page): Promise<void> => {
	await page.addInitScript(
		(entry: TStorageEntry): void => window.localStorage.setItem(entry.key, entry.value),
		{ key: LOCALE_KEY, value: LOCALE },
	);
	await page.goto(`${BASE_URL}${ROUTES.SIGN_IN}`);
	await page.fill(SELECTOR.CODE, TOKEN);
	await page.click(SELECTOR.SUBMIT);
	await page.waitForURL(`**${ROUTES.LIVE}`);
	await page.waitForSelector(SELECTOR.QUEUE_CARD);
	await page.waitForSelector(SELECTOR.MAP);
};

const hasTrace = async (page: Page): Promise<boolean> =>
	page.waitForSelector(SELECTOR.TRACE, { timeout: TRACE_TIMEOUT_MS }).then(
		(): boolean => true,
		(): boolean => false,
	);

const openCriticalWithTrace = async (page: Page, card: number): Promise<void> => {
	const cards = page.locator(SELECTOR.CRITICAL_CARD);
	if (card >= (await cards.count())) {
		throw new Error(NO_TRACED_ALARM);
	}
	await cards.nth(card).locator(SELECTOR.BUTTON).last().click();
	await page.waitForSelector(SELECTOR.DIALOG);
	if (await hasTrace(page)) {
		chosen.card = card;
		return;
	}
	await page.keyboard.press("Escape");
	await page.waitForSelector(SELECTOR.DIALOG, { state: "detached" });
	await openCriticalWithTrace(page, card + 1);
};

const SHOTS: TShot[] = [
	{ file: "01-live-control-room.png", prepare: settle },
	{
		file: "02-acknowledge-alarm.png",
		prepare: async (page) => {
			await openCriticalWithTrace(page, 0);
			await settle(page);
		},
	},
	{
		file: "03-alert-detail.png",
		prepare: async (page) => {
			await page.keyboard.press("Escape");
			await page.locator(SELECTOR.CRITICAL_CARD).nth(chosen.card).locator(SELECTOR.LINK).click();
			await page.waitForSelector(SELECTOR.CHART);
			await settle(page);
		},
	},
	{
		file: "04-shift-report.png",
		prepare: async (page) => {
			await page.goto(`${BASE_URL}${ROUTES.REPORTS}`);
			await page.waitForSelector(SELECTOR.CHART);
			await settle(page);
		},
	},
	{
		file: "05-fleet-health.png",
		prepare: async (page) => {
			await page.goto(`${BASE_URL}${ROUTES.FLEET}`);
			await settle(page);
		},
	},
];

const capture = async (browser: Browser): Promise<void> => {
	const page = await browser.newPage({
		viewport: VIEWPORT,
		deviceScaleFactor: 1,
		locale: BROWSER_LOCALE[LOCALE] ?? BROWSER_LOCALE.en,
	});
	await signIn(page);
	for (const shot of SHOTS) {
		if (!ONLY || ONLY.split(",").some((part) => shot.file.includes(part))) {
			await shot.prepare(page);
			await page.screenshot({ path: `${OUT_DIR}${shot.file}`, animations: "disabled" });
		}
	}
	await page.close();
};

const main = async (): Promise<void> => {
	mkdirSync(OUT_DIR, { recursive: true });
	const browser = await chromium.launch(CHANNEL ? { channel: CHANNEL } : {});
	try {
		await capture(browser);
	} finally {
		await browser.close();
	}
};

await main();
