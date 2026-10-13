# Design system: Control room

A dark interface for a mine control room that runs around the clock with the lights kept low. Supervisors watch it for twelve-hour shifts, often at night, and glance at it from a seat while they talk on the radio. The design does three things for them: it keeps the room dark (no bright panels that ruin night vision or reflect on other screens), it keeps colour for status only, so an alarm is the brightest thing on screen, and it follows alarm-management practice from ANSI/ISA-18.2: every alarm needs a response, alarms are prioritised, and floods are prevented.

The tokens are CSS custom properties in `dashboard/src/styles/tokens.css`; `dashboard/src/styles/tokens.test.ts` checks the palette and its contrast in code. The cab debug viewer (`edge/edge_agent/viewer.py`) uses the same colours in OpenCV's BGR order.

## Principles

- Colour is reserved for status, and each status colour keeps one meaning on every screen
- Severity always pairs a shape, a colour and a text label, never colour alone
- Only unacknowledged critical alarms blink; everything else is still
- Every time, speed, count and duration uses tabular numerals, so live values do not jitter
- The queue is the work list: unacknowledged first, then priority, then fresh before late, then the longest wait
- Copy exists in English and Bahasa Indonesia, chosen per supervisor

## Colour

| Token | Hex | Role | Contrast on background / surface |
| --- | --- | --- | --- |
| `--color-bg` | `#0b1117` | Page background: a blue-grey near black, softer than pure black, so text does not halo | |
| `--color-surface` | `#111a22` | Panels, the top bar and the navigation rail | |
| `--color-surface-raised` | `#16222d` | Hover, the selected row, chips and the active navigation item | |
| `--color-border` | `#22303c` | Panel and table borders | |
| `--color-border-strong` | `#33475a` | Inputs, secondary buttons, the pit outline | |
| `--color-text` | `#e6edf3` | Primary text, off-white to limit glare | 16.1 : 1 / 14.9 : 1 |
| `--color-muted` | `#8b9bab` | Secondary text, labels, units, the unknown status | 6.7 : 1 / 6.2 : 1 |
| `--color-critical` | `#ff4d4f` | Critical alarms (microsleep, head nod, a stop in a no-stop zone), the ALARM state, the waiting count | 5.8 : 1 / 5.4 : 1 |
| `--color-warning` | `#ffb020` | Warnings (eyes off road, phone use, rising PERCLOS, overspeed), the CAUTION state, delayed links, invalid inputs | 10.4 : 1 / 9.6 : 1 |
| `--color-normal` | `#2ecc71` | Trucks reporting within limits, online links, a saved change; kept small so it never competes with an alarm | 9.0 : 1 / 8.4 : 1 |
| `--color-info` | `#22d3ee` | Info records, calibrating, focus rings, the selected option, landmark outlines in the cab viewer | 10.5 : 1 / 9.7 : 1 |
| `--color-on-status` | `#0b1117` | Text on a filled status badge (5.8 : 1 on critical, higher on the others) | |

Tints (`--color-critical-tint` and the others, 12 to 14 percent opacity) colour the background of an unacknowledged alert card without lowering text contrast. Map colours (`--color-map-road`, `--color-map-zone`, `--color-map-pit`) stay in the grey family so trucks carry the only colour on the map.

## Typography

Inter Variable for every text, bundled with `@fontsource-variable/inter` so the dashboard needs no font CDN. Sizes: 12, 13, 14 (body), 16, 20 and 28 px; weights 400, 500, 600 and 700; line height 1.45. The `num` class sets `font-variant-numeric: tabular-nums` on every number. Truck numbers are bold and set apart; KPI values are 28 px; panel titles are 16 px semibold; column headers are 12 px uppercase with a little letter spacing.

## Spacing, radii and layout

Spacing steps of 4, 8, 12, 16, 20, 24 and 32 px (`--space-1` to `--space-8`). Radii of 4 px (inputs, chips), 8 px (cards, buttons), 12 px (panels, dialogs) and a pill for badges and counters. The shell is a 56 px top bar and a 76 px navigation rail. Below 1100 px the panels stack in one column and the map legend moves under the map; below 720 px the rail becomes a bottom bar, down to 390 px phones, where the top bar keeps the logo and hides the product name visually but not from screen readers.

## Status shapes

| Status | Shape | Used for |
| --- | --- | --- |
| Critical | Diamond | Critical severity, ALARM state |
| Warning | Triangle | Warning severity, CAUTION state, delayed link |
| Normal | Filled circle | NORMAL state, online link |
| Info | Rounded square | Info severity, calibrating, connecting |
| Unknown | Hollow dashed circle | No signal: a truck that stopped reporting is shown as unknown, never as normal |

## Components

In-house React components on the tokens and CSS modules, no component library:

- `Panel`, the titled surface every screen is built from
- `StatusShape` and `StatusBadge`: shape plus text, optionally filled, optionally blinking
- `EmptyState`, `ErrorState` (specific copy per error code, the request id as a reference, a retry button) and `Skeleton` for loading
- Alarm queue: `AlertCard` (severity, age, kind, a one-line summary, truck, operator, zone, speed, chips for repeats, re-alarm, cleared, late) with Acknowledge and, for shelvable kinds, Shelve; `ShelvedList` under the queue
- `AckDialog` (suggested response, signal trace, action choice, note required for a false alarm) and `ShelveDialog` (duration, reason), both on the native `dialog` element
- `PitMap`: SVG layers for the pit outline, zones (hatched when no-stop), roads, speed-limit signs, truck markers whose labels move aside to keep clear of each other, the zone names and the speed signs, a scale bar and a legend
- `TruckList` and `FleetTable` with status badges and heartbeat age
- `SignalTrace`: eye closure and head pitch around the event, the 80 percent line, a hover readout
- `HourChart`: stacked events by hour of shift with an accessible table behind it
- `OperatorTable`, KPI tiles, the threshold editor and `LocaleSwitch`

## Motion

The only animation is the blink of an unacknowledged critical alarm: a one-second on/off step, never a fade. With `prefers-reduced-motion` the blink becomes a steady critical outline. Live updates replace values in place without transitions.

## Accessibility rules

- Text and every status colour reach WCAG AA (4.5 : 1) on the background, the surface and the raised surface; `tokens.test.ts` fails the test suite otherwise
- Status is never colour alone: shape and text always come with it, in the queue, the tables, the map legend and the cab viewer
- Focus is visible everywhere (a 2 px background gap and a 2 px info ring)
- Dialogs use the native `dialog` element, so focus is trapped and Escape closes them
- The live connection state is announced with `role="status"`; errors use `role="alert"`
- The pit map and the trace carry text labels; the hour chart has a hidden table with every bucket
- The page language follows the chosen locale (`lang` on the document)

## Why this fits

A control room at night is dark on purpose. Bright white dashboards light up faces, reflect on windows and take minutes of re-adaptation after each glance, so the surfaces sit close to black and the text is off-white rather than white. Supervisors watch for hours, and an interface where everything is coloured trains them to ignore colour; here a screen of normal trucks is mostly grey with small green marks, and red appears only for the alarms that need someone to act at once: a microsleep, a nod, a truck stopped where it can be hit. Shape and text with every colour keep status readable for colour-blind supervisors and on a projector that shifts hues. Tabular numerals keep a live clock and moving speeds from jittering. Bahasa Indonesia copy lets a control room in Kalimantan or Sumatra run the console in its own working language.
