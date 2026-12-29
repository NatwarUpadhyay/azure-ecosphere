# ADR 0013 — Frontend test suite and the pitch surface

- **Status:** Accepted
- **Date:** 2026-12-29
- **Release:** v1.8.0
- **Related:** [pitch-and-pricing.md](../pitch-and-pricing.md), [vc-swarm.md](../vc-swarm.md), ADR 0001 (testing strategy)

## Context

v1.7.0 shipped a large console (7 tabs, 50 VC critics, 50 runnable founder
features) with backend tests only. The console had browser spot checks and a
bundle-size budget, but no automated frontend tests. A regression in a panel or
the landing page could ship without any CI failure.

The landing page also lacked the business story a founder needs for a
Y Combinator or seed pitch: the problem and why now, the customer segments,
proposed pricing, and an honest gap list. Students needed a clear fork path and
truthful resume keywords, including how to describe the agent loop.

## Decision

1. **Add Vitest + Testing Library to the console.**
   - Dev dependencies: `vitest`, `jsdom`, `@testing-library/react`,
     `@testing-library/jest-dom`, `@testing-library/user-event`,
     `@vitest/coverage-v8`.
   - Config lives in `vite.config.js`: `environment: "jsdom"`, setup file
     `src/test/setup.js`, test pattern `src/**/*.test.{js,jsx}`.
   - Coverage uses the v8 provider with thresholds of 70% for statements,
     branches, functions, and lines. Tests cover all 7 panels and the shared
     API client (49 tests in 7 files).
   - CI runs `npm ci`, then `npm run test:coverage`, then the existing build
     and size budget. `package.json` gains `test` and `test:coverage` scripts.
     CI uses Node 22 because jsdom 31 depends on undici 8, which needs Node
     22.19 or newer.
2. **Add a business surface to the landing page** in
   `src/api/console-ui/src/components/PitchSections.jsx`:
   - **Pitch**: problem, why now, wedge, business model, honest traction, ask.
   - **Customers**: four buyer segments with buyer, pain, and outcome.
   - **Pricing**: Community $0, Paid pilot $5,000 / 30 days, Team $1,500 /
     month, Enterprise $40,000+ / year, plus how the numbers are set.
   - **Agent loop**: the shipped 7-step harness loop and the multi-agent
     handoff loop; the general tool-calling loop is marked as roadmap R14, not
     shipped.
   - **For students**: three-step fork guide and an ATS keyword list that maps
     to real files.
3. **Keep the pricing honest.** The pricing grid says it is a proposed 2026
   model, not a validated market price, not a quote, and that there are zero
   paying customers today. Azure consumption is billed by the customer's own
   subscription. `docs/pitch-and-pricing.md` holds the full pricing, buyer,
   price-test, and student/ATS notes.
4. **Tests for the docs surface.** `tests/test_release.py` checks that the
   frontend test stack, CI step, and pitch/pricing docs stay wired so a future
   cleanup cannot remove them silently.

## Consequences

- A frontend regression in the landing page, tabs, VC swarm, agent team,
  memory, planner, context, eval gate, chat, or quickstart now fails CI.
- Test count: 334 backend tests plus 49 frontend tests (383 total). The
  frontend coverage gate starts at 70% and can be raised as tests grow.
- The console bundle grows for the new sections (about 97 kB JS / 10 kB CSS
  gzip, still inside the 110/15 kB budget).
- The pricing surface creates a risk: readers may treat proposed prices as an
  offer. The page and docs repeat that the numbers are unvalidated, with zero
  paying customers. Do not remove those markers.
- **Not verified:** demand at these prices, willingness to pay, live Azure
  costs, certifications, customer traction, market size, and the effect of ATS
  keywords on any real hiring pipeline.
