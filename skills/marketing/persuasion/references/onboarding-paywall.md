# Onboarding and paywalls

The biggest lever is rarely the paywall copy. It is whether users reach the **aha** - the first moment the product does its one thing for them - before they are asked to pay. Find where the aha happens and how many users get there; if most drop before it, fix that first.

## What the market data says

Vendor reports on their own customers, so read them as direction, not effect sizes.

- **Model.** Hard paywalls reach 10.7% download-to-paid by day 35 vs 2.1% for freemium, with similar year-one retention ([RevenueCat SOSA 2026](https://revenuecat.com/blog/growth/subscription-app-trends-benchmarks-2026)). Health & Fitness medians: 6.9% download-to-trial, about 38% trial-to-paid, 82% of trials start on install day ([summary](https://sahha.ai/blog/health-app-monetization-first-month/)). Day 0 decides most of it.
- **Trial length.** 55% of 3-day-trial cancellations happen on day 0; trials of 17-32 days convert 42.5% vs 25.5% for under 4 days ([RevenueCat SOSA part 2](https://www.revenuecat.com/sosa-2026-insights-part-2)).
- **What wins tests.** Offer changes (trial, plan length, localization) win far more often than copy or visual-only changes, which win about 35% of the time ([Adapty](https://adapty.io/blog/health-fitness-app-subscription-benchmarks)). Among winners: annual pre-selected with the trial +25-40%, a trial timeline +12-36%, a headline in the user's own goal +13-35%, yet only about 2% of paywalls personalize the headline ([Adapty](https://adapty.io/blog/markdown/paywall-optimization-tests.md)).
- **Value first, in one fitness case:** a real 7-minute workout before the paywall took trial-to-paid from 34% to 47% and halved refunds, though trial starts fell ([Kiko](https://meetkiko.com/case-studies/fitness-app-paywall/index.md)). Judge by paying users and refunds, not trial starts.
- **Abandon offer.** One offer after a dismissed paywall brought 17% of revenue across 18 companies, with lower refunds ([Superwall](https://superwall.com/blog/17-revenue-boost-with-transaction-abandon-paywalls-a-case-study)). Discounts deeper than about 30% cut six-month revenue per subscriber.

## The flow as an arc

- **Before** - the user's own words: the goal and the blockers they chose in the quiz. Blockers are ready-made loss framing; collected and left in analytics, they are wasted.
- **Break** - the first real use of the product, as early as the flow allows.
- **Climb** - small commitments that cost a little more each time (a choice, a first effort, a signed goal). Each screen should earn the next; a screen that only collects data is a step down.
- **Turn** - the aha, created by the product doing its one thing.
- **Land** - a projection or plan reveal in the user's terms, flowing straight into the paywall while the peak is fresh.

## The paywall

- Headline in the user's goal, not a generic offer.
- One true reason the price is fair, ideally something the product already stands for.
- Two or three plans that are easy to compare, one recommended and pre-selected. Anchor with real prices: the annual price beside what the shorter plan costs over a year.
- A trial timeline, with the price shown at the billing step and a reminder before the charge.
- The billed amount is the most prominent price on the screen; "then $X/year, renews until cancelled" sits near the button. Apple requires this, and it lowers refunds.
- Social proof only from real reviews, matched to the user's goal where possible.

## Hesitation

At most one abandon offer, shown once, shallow discount. Better still, ask why: time, money or fit maps to the three gaps (cost of waiting, proof, risk). Win-back after cancellation rarely works (about 5% of cancelled annual subscribers return), so the effort belongs before cancellation.

## Measuring

A/B tests need traffic: at a 10% baseline, detecting a 20% lift takes roughly 3,800 users per variant. Below that, change one thing at a time and compare before and after against the same funnel window. Score install-to-paid and refunds; trial starts alone reward pushier flows.

## Before shipping

Check the store and legal rules in [evidence.md](evidence.md) (Apple 3.1.2, ROSCA, EU DFA). Streak or "you'll lose X" mechanics need to be optional and true.
