# Accessibility audit (WCAG 2.2 AA, automated)

Date: 2026-12-05. Tool: axe-core 4.x via Playwright on Microsoft Edge (headless, 1280x900), tags `wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa`.
Reproduce: see the header of `frontend/scripts/a11y-audit.cjs` (frontend must run on port 3000).

## Result

| Page | Before | After fixes |
|---|---|---|
| `/` | color-contrast x5 | no violations |
| `/jobs` | color-contrast x7 | 6 flagged, all in the header nav, judged **false positives** (see below); the 1 real item (empty-state hint text) is fixed |
| `/login` | color-contrast x2 | no violations |
| `/register` | color-contrast x2 | no violations |
| `/forgot-password`, `/privacy-policy`, `/terms-of-use` | none | none |

Fixes (text colours darkened to reach 4.5:1): landing hero subtitle, "Forgot password?" link, "or continue with Google" divider text (login and register), inactive role toggle on register, job list empty-state hint, feedback badge, header "Signed in as".

False positive on `/jobs`: axe measured white nav text against the page's near-white body colour, but the header is painted over a blue gradient (sampled background about `rgb(0,66,193)` to `rgb(0,87,201)`, where white text is above 7:1). Confirm visually.

## Not covered (be honest in the viva)
- Automated tools find only part of the WCAG problems; manual checks are still needed: keyboard-only use, visible focus, screen-reader reading order, zoom/reflow at 400%, motion preferences (the site uses framer-motion animation; `prefers-reduced-motion` is not verified).
- Pages behind login (seeker and company dashboards, interview screen, application modal) were **not** audited.
- Mobile viewport not audited.
- The audit ran against the development server, not a production build.

## Next steps
1. Run the audit with a logged-in session for the dashboards and the application modal.
2. Add a CI job running axe on key pages against a production build.
3. Manual keyboard and screen-reader pass (NVDA) on apply and interview flows.
