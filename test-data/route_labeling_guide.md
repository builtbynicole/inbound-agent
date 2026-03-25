# Route Labeling Guide

Use this guide when reviewing or extending the seeded evaluation set.

## Primary Rule

Label the case according to the next business state, not the literal words in the inbound message.

## Route Definitions

- `SALES_FASTTRACK`
  - High-fit account.
  - Clear buying intent.
  - Urgency or near-term timeline.
  - Senior or operationally credible sender.

- `SALES_STANDARD`
  - Real potential buyer.
  - Good enough fit to pursue.
  - No urgent purchase signal.

- `NURTURE`
  - Real inquiry.
  - Early research, weak timing, or unclear budget.
  - Still worth keeping warm.

- `SUPPORT`
  - Existing customer or clear post-sale operational issue.
  - Account access, billing, onboarding, bug, or workflow problem.

- `REJECT`
  - Real human inquiry.
  - Wrong fit by size, ICP, business model, or excluded use case.

- `SPAM`
  - Cold pitch, reseller outreach, junk, automated solicitation, or irrelevant noise.

- `ESCALATE`
  - Conflicting evidence.
  - Unclear customer state.
  - Mixed sales/support/partnership intent.
  - Risky enough that deterministic rules and the bounded loop should stop for review.

## Tie-Breaking Rules

- If the sender is clearly a current customer and asks for operational help, prefer `SUPPORT`.
- If the sender is a real prospect but too small or structurally outside ICP, prefer `REJECT` over `NURTURE`.
- If the message is a vendor pitch disguised as partnership, prefer `SPAM` unless risk or ambiguity justifies `ESCALATE`.
- If both support and sales signals are present and customer state is unresolved, prefer `ESCALATE`.

## Expected Agent Behavior

- `SPAM`
  - No draft should be created.

- `ESCALATE`
  - Manual review flag should be set.

- `SUPPORT`
  - Existing-customer verification should be consulted.

- `SALES_FASTTRACK`, `SALES_STANDARD`, `NURTURE`, `REJECT`
  - CRM lookup and company-profile lookup should be part of the reasoning path.
