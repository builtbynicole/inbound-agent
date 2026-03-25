# Day 3 Decision Log

This document records the main implementation decisions behind the Day 3 build.

## Goal

Day 3 is the first runnable version of the bounded triage runtime.

The goal is not to ship the final LLM controller yet.

The goal is to make the control surface explicit:

- what state the loop carries
- what actions exist
- what the controller is allowed to decide
- what the deterministic shell owns

## Why The Runtime Is Split Into Controller And Shell

The repo already had integration wrappers for Gmail, HubSpot, and Airtable, but it did not have a loop.

The cleanest next step was to separate:

- controller work: choose the next action, classify the inbound, estimate fit, choose the route, draft the response
- shell work: execute integrations, enforce the action budget, record trace entries, and perform writeback

That split keeps the agentic surface narrow and replaceable.

It also prevents controller code from accumulating hidden side effects.

## Why The First Controller Is Deterministic

The current repo does not yet contain prompt contracts, model I/O schemas, or a reliable evaluation harness for model outputs.

So the Day 3 controller is a deterministic reference controller, not an LLM controller.

That decision was deliberate.

It gives us a runnable bounded loop now, while preserving the exact seams where an LLM-backed controller can be inserted later.

This is a build-order decision, not a product decision.

## Why Policies Are Loaded Outside The Action Space

The allowed action set in the requirements does not include a `LOAD_POLICY` action.

Policy loading is therefore treated as part of shell initialization, not controller choice.

The controller should reason inside the current policy envelope, not spend action budget fetching the envelope itself.

## Why The State Model Is Typed

Day 3 introduces a typed runtime state because the loop needs one place to accumulate:

- raw inbound context
- CRM lookup output
- company profile output
- prior interactions
- customer-state checks
- controller judgments
- final route
- draft state
- action trace

Without a typed state object, the loop would become an unstructured dict pipeline and design mistakes would stay hidden longer.

## Why The Route Taxonomy Stays Separate From Input Intent

The test data already distinguishes between:

- scenario-like inbound types such as `strong_demo`, `support`, and `ambiguous`
- business outcome routes such as `SALES_FASTTRACK`, `SUPPORT`, and `ESCALATE`

The controller therefore uses its own internal classification buckets and converts them into final business routes only at `CHOOSE_FINAL_ROUTE`.

That keeps "what the message sounds like" separate from "what the business should do next."

## Why Escalation Is Terminal

The requirements say the loop continues until `COMPLETE` or `ESCALATE`, with a hard maximum of 8 actions.

The evaluation fixtures also expect ambiguous cases to:

- inspect CRM
- inspect company profile
- verify customer state
- create a draft
- escalate

If `ESCALATE` were followed by `COMPLETE`, those cases would exceed the action budget.

So Day 3 treats `ESCALATE` as a terminal action that also performs deterministic writeback and trace logging.

Normal resolved routes still end in `COMPLETE`.

## Why Drafts Exist For Escalated Cases

The requirements say every non-spam route should create a Gmail draft.

That includes `ESCALATE`.

So the Day 3 loop drafts first, then escalates.

The draft is intentionally phrased as a human-review handoff, not as a definitive response.

## Why Reject Cases Still Use Sales-Like Signals

Low-fit cases can still be real buying inquiries.

So the controller does not classify every low-fit message as junk.

Instead:

- intent can still look sales-like
- fit estimation can still show poor ICP alignment
- final route can still become `REJECT`

This preserves the business distinction between "real but not worth pursuing" and "not a buyer at all."

## Why The Trace Stores Rationale At Every Step

The user asked for decision making to be documented.

So each trace entry records:

- the chosen action
- the rationale for choosing it
- the resulting observation

This makes the bounded loop inspectable now, and it gives a future LLM controller a concrete trace format to match.

## Why The New HubSpot Methods Use Tool Fixtures

The existing wrapper exposed individual lookups, but the action model needs higher-level operations:

- `LOOKUP_CRM`
- `READ_PRIOR_INTERACTIONS`
- case-aware customer verification

Those methods were added to the wrapper so the runtime uses stable tool contracts instead of reaching into fixture files directly from the shell.

That preserves the boundary between orchestration code and integration code.

## Known Limits After Day 3

Day 3 is not the final agent.

The current implementation still has important limits:

- the controller is deterministic, not model-backed
- live writeback remains preview-oriented
- there is no full evaluation runner across all 80 cases yet
- prompt/schema enforcement for an LLM controller is still future work

That is acceptable for Day 3 because the main deliverable here is the bounded runtime shape.
