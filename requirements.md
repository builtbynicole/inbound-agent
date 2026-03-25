# Requirements

## Purpose

Build a demoable inbound triage agent that uses real integrations and synthetic-but-realistic data to triage inbound requests end to end. The AI owns a bounded task loop: it chooses what context to inspect next, selects a final route, drafts a response, and stops when triage is complete.

This requirements document is derived from [the PRD](/Users/yanibu/Inbound-agent/inbound_triage_agent_prd_level4.docx) and extends it with ROI-calculator and telemetry requirements needed for business-value reporting.

## Product Scope

- Personal portfolio project, not an enterprise deployment.
- Real integrations:
  - Gmail
  - HubSpot Free CRM
  - Airtable
- Real channels:
  - one Gmail inbox
  - one web form
- Synthetic businesses, contacts, and inbound requests on real systems.
- One bounded controller, not multiple agents.
- Hard step limit of 8 actions.
- Final routes:
  - `SALES_FASTTRACK`
  - `SALES_STANDARD`
  - `NURTURE`
  - `SUPPORT`
  - `REJECT`
  - `SPAM`
  - `ESCALATE`

## Functional Requirements

- System accepts inbound from Gmail and web form.
- System creates a triage task with initial state.
- LLM controller chooses one allowed action at a time.
- Shell executes deterministic lookups and appends results to state.
- Loop continues until `COMPLETE` or `ESCALATE`, with a hard maximum of 8 steps.
- Agent must choose a final route before `COMPLETE`.
- HubSpot contact and company records must be created or updated with custom AI fields.
- Gmail draft must be created for every non-spam route.
- Full action trace must be written to Airtable.
- Any parse or tool failure must fall back to `ESCALATE`.

## Allowed Action Set

- `READ_INBOUND`
- `LOOKUP_CRM`
- `LOOKUP_COMPANY_PROFILE`
- `READ_PRIOR_INTERACTIONS`
- `CLASSIFY_INTENT`
- `ESTIMATE_FIT`
- `CHECK_EXISTING_CUSTOMER`
- `CHOOSE_FINAL_ROUTE`
- `ESCALATE`
- `DRAFT_RESPONSE`
- `COMPLETE`

## Deterministic Shell Requirements

- Enforce strict JSON schema on all controller outputs.
- Restrict the controller to the allowed action space only.
- Validate all tool request and response contracts.
- Enforce blocked-domain and excluded-role policy rules.
- Enforce max step count.
- Prevent hidden side effects and arbitrary tool usage.
- Execute writeback through deterministic wrappers only.

## Data Requirements

- Synthetic seed data must cover:
  - 60 companies
  - 120 contacts
  - 80 inbound cases
- Airtable must support:
  - `Companies`
  - `Contacts`
  - `InboundCases`
  - `Policies`
  - `ActionTrace`
  - `Eval`
- Generated evaluation fixtures must include:
  - company seed data
  - contact seed data
  - gold-label inbound cases
  - tool fixtures
  - expected route outcomes
  - route labeling guide

## Evaluation Requirements

- Primary metric: route accuracy against the seeded gold-label inbound set.
- Secondary metrics:
  - escalation precision
  - support-vs-sales confusion
  - average step count
  - response draft quality
- Target:
  - at least 80% route accuracy on obvious cases
  - sensible escalation on hard or conflicting cases

## Non-Functional Requirements

- Average triage time under 20 seconds in demo conditions.
- 100% schema-valid controller outputs.
- 100% action-space compliance.
- Safe fallback to `ESCALATE` on tool or parse failure.
- Full traceability of decisions and writebacks.

## HubSpot Writeback Contract

Required custom fields:

- `ai_route`
- `ai_confidence`
- `ai_summary`
- `source_channel`

Native HubSpot fields remain configurable until business rules are finalized:

- `lifecyclestage`
- `hs_lead_status`

## ROI Calculator Requirements

The repo must include an ROI calculator in two forms:

- Python script
- Static HTML calculator

The calculator must:

- expose all inputs as editable
- seed the reduced editable input set with benchmark or benchmark-informed defaults for a B2B SaaS company with 500-1000 employees
- keep secondary funnel assumptions fixed and documented
- seed agent telemetry with placeholder values
- show labor savings, incremental pipeline, incremental revenue, annual benefit, annual cost, ROI, and payback
- make source assumptions visible
- stay simple enough to communicate the business case quickly

## ROI Inputs

### User-editable business inputs

- monthly inbound volume
- hot lead share
- average contract value
- current hot-lead SLA hit rate
- current manual triage minutes per case
- blended loaded hourly labor cost
- annual system cost
- one-time implementation cost

### Agent-side telemetry inputs

- agent average triage minutes per case
- agent hot-lead SLA hit rate

### Fixed benchmark assumptions

- SLA realization factor
- high-intent meeting rate
- meeting-to-opportunity conversion
- opportunity-to-close conversion

## ROI Event Schema

The agent backend must emit enough telemetry to replace placeholder metrics with real measurements.

### Required event types

- `inbound.received`
- `triage.started`
- `triage.action_selected`
- `triage.tool_executed`
- `triage.route_chosen`
- `triage.draft_created`
- `triage.crm_updated`
- `triage.completed`
- `triage.escalated`
- `triage.failed`

### Common event envelope

- `event_id`
- `event_name`
- `event_timestamp`
- `case_id`
- `session_id`
- `source_channel`
- `environment`
- `agent_version`

### Inbound context fields

- `sender_email`
- `sender_domain`
- `subject`
- `message_length_chars`
- `detected_language`
- `existing_customer_hint`

### Routing and quality fields

- `final_route`
- `route_confidence`
- `ambiguity_level`
- `requires_manual_review`
- `route_accuracy_label`
- `qa_reviewed`

### Timing fields

- `time_to_first_action_ms`
- `time_to_final_route_ms`
- `time_to_draft_ms`
- `time_to_complete_ms`
- `human_handoff_delay_ms`

### Efficiency and labor fields

- `step_count`
- `human_touched`
- `manual_review_required`
- `estimated_manual_minutes_baseline`
- `estimated_manual_minutes_actual`
- `hours_saved_estimate`

### Sales-value fields

- `is_hot_lead`
- `hit_hot_lead_sla`
- `meeting_booked`
- `opportunity_created`
- `closed_won`
- `estimated_contract_value_usd`

### Support-value fields

- `is_existing_customer`
- `support_route_correct`
- `misroute_corrected`
- `after_hours_case`

### Output fields

- `draft_created`
- `draft_sent`
- `draft_acceptance_state`
- `crm_writeback_success`
- `crm_record_ids`
- `airtable_trace_id`

## Baseline Assumption Notes

The ROI defaults use a mix of direct benchmarks and inferred placeholders.

- Directly benchmarked or benchmark-ranged:
  - 28% selling time for sales reps
  - 42-hour average response time
  - 7% five-minute SLA attainment
  - 75-80% meeting rate for high-intent leads
  - 42% SQL-to-opportunity
  - 22% opportunity-to-close for SDR-sourced deals
  - $25k-$50k mid-market ACV range
  - BLS wage benchmarks for support and sales roles
- Inferred placeholders:
  - monthly inbound volume
  - blended loaded hourly labor cost
  - annual platform/model/maintenance cost
  - implementation cost

These inferred values must remain editable and should be replaced with customer-specific values in production.

## Source References

- Salesforce sales research, December 8, 2022
  - https://www.salesforce.com/uk/news/stories/sales-research-2023/
- Gradient Works B2B sales benchmarks, January 26, 2024
  - https://www.gradient.works/blog/2024-b2b-sales-benchmarks
- XANT lead-response research, November 20, 2013
  - https://resources.insidesales.com/blog/xant-com-research-finds-more-companies-are-responding-to-leads-but-not-fast-enough/
- Zendesk CX Trends 2026 press release, November 18, 2025
  - https://www.zendesk.com/newsroom/press-releases/contextual-intelligence-becomes-the-new-standard-for-exceptional-customer-experience-in-2026/
- Intercom SMARTY case study
  - https://www.intercom.com/customers/smarty
- BLS customer service representative wages, August 28, 2025
  - https://www.bls.gov/ooh/office-and-administrative-support/customer-service-representatives.htm
- BLS wholesale trade wages, March 11, 2026
  - https://www.bls.gov/iag/tgs/iag42.htm
- Paddle State of SaaS meta report, April 7, 2022
  - https://www.paddle.com/resources/state-of-saas-meta-report

## Current Project Assets

The repo already contains these working artifacts and they should be treated as source material for implementation:

- PRD source document
  - [inbound_triage_agent_prd_level4.docx](/Users/yanibu/Inbound-agent/inbound_triage_agent_prd_level4.docx)
- Seed-data package
  - [test-data/README.md](/Users/yanibu/Inbound-agent/test-data/README.md)
  - [test-data/route_labeling_guide.md](/Users/yanibu/Inbound-agent/test-data/route_labeling_guide.md)
  - [test-data/generated/companies.json](/Users/yanibu/Inbound-agent/test-data/generated/companies.json)
  - [test-data/generated/contacts.json](/Users/yanibu/Inbound-agent/test-data/generated/contacts.json)
  - [test-data/generated/inbound_cases.json](/Users/yanibu/Inbound-agent/test-data/generated/inbound_cases.json)
  - [test-data/generated/eval_cases.json](/Users/yanibu/Inbound-agent/test-data/generated/eval_cases.json)
  - [test-data/generated/tool_fixtures.json](/Users/yanibu/Inbound-agent/test-data/generated/tool_fixtures.json)
- ROI calculator package
  - [roi-calculator/README.md](/Users/yanibu/Inbound-agent/roi-calculator/README.md)
  - [roi-calculator/calculator.py](/Users/yanibu/Inbound-agent/roi-calculator/calculator.py)
  - [roi-calculator/index.html](/Users/yanibu/Inbound-agent/roi-calculator/index.html)
  - [roi-calculator/defaults.json](/Users/yanibu/Inbound-agent/roi-calculator/defaults.json)
- Integration scaffold
  - [.env.example](/Users/yanibu/Inbound-agent/.env.example)
  - [pyproject.toml](/Users/yanibu/Inbound-agent/pyproject.toml)
  - [triage_agent/config.py](/Users/yanibu/Inbound-agent/triage_agent/config.py)
  - [triage_agent/fixtures.py](/Users/yanibu/Inbound-agent/triage_agent/fixtures.py)
  - [triage_agent/integrations/airtable.py](/Users/yanibu/Inbound-agent/triage_agent/integrations/airtable.py)
  - [triage_agent/integrations/hubspot.py](/Users/yanibu/Inbound-agent/triage_agent/integrations/hubspot.py)
  - [triage_agent/integrations/gmail.py](/Users/yanibu/Inbound-agent/triage_agent/integrations/gmail.py)
  - [scripts/import_seed_data.py](/Users/yanibu/Inbound-agent/scripts/import_seed_data.py)
  - [scripts/verify_integrations.py](/Users/yanibu/Inbound-agent/scripts/verify_integrations.py)

## Integration Strategy

The integration layer should follow these rules:

- Airtable is the real control plane for synthetic seed data, policies, traces, and evaluation records.
- HubSpot is the real CRM system of record for contact and company lookup plus writeback.
- Gmail is the real communication channel for inbound email and draft creation.
- Local JSON fixtures remain the deterministic fallback for development and automated tests.
- Every integration wrapper must support:
  - fixture mode
  - live mode
- The LLM must never call raw external APIs directly.
  - All external access must happen through deterministic wrappers.

## Seed Data Source-of-Truth Rules

- Local generated JSON and CSV files are the authoring source for seeded entities.
- Airtable is the hosted mirror of the synthetic seed data.
- HubSpot seeding is limited to contacts and companies needed for realistic lookup and writeback flows.
- Evaluation fixtures remain local-first even if mirrored into Airtable.
- If seeded platform data drifts from local fixture data, the local fixture set wins unless an intentional reseed has been performed.

## Integration Setup Prerequisites

These are required before live integration work can be completed:

- Airtable base created
- HubSpot Free CRM account created
- Gmail inbox created for the demo
- Credentials or OAuth app configuration available for each service
- Confirmed table names and field names if they differ from the PRD defaults

## Required Secrets And Config

These values should exist in environment configuration before live mode is expected to work:

- `AIRTABLE_TOKEN`
- `AIRTABLE_BASE_ID`
- `HUBSPOT_ACCESS_TOKEN`
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REFRESH_TOKEN`
- `GMAIL_INBOX_ADDRESS`
- `APP_ENV`
- `OPENAI_API_KEY`

If a secret is missing:

- fixture mode should still work
- live mode should fail fast with clear validation errors

## Planned External Data Mappings

### Airtable tables

- `Companies`
  - maps from generated company seed records
- `Contacts`
  - maps from generated contact seed records
- `InboundCases`
  - maps from generated inbound-case seed records
- `Policies`
  - maps from policy definitions and blocked-domain or excluded-role rules
- `ActionTrace`
  - stores per-case action sequence and tool outputs
- `Eval`
  - stores evaluation expectations or run results when needed for demos

### HubSpot objects

- Contacts
  - email is the primary lookup key
- Companies
  - domain is the primary lookup key
- Custom properties
  - `ai_route`
  - `ai_confidence`
  - `ai_summary`
  - `source_channel`

### Gmail artifacts

- inbound email message metadata
- draft reply for all non-spam outcomes
- thread ID or message ID for traceability

## Tool Wrapper Requirements

The first deterministic wrappers to implement are:

- `lookup_crm`
  - HubSpot contact and company lookup
- `lookup_company_profile`
  - Airtable company profile lookup
- `read_prior_interactions`
  - CRM notes, prior email context, or placeholder thread history
- `check_existing_customer`
  - deterministic customer-state check
- `write_crm_outcome`
  - HubSpot writeback
- `create_gmail_draft`
  - Gmail draft creation
- `log_action_trace`
  - Airtable trace write

Each wrapper must define:

- request schema
- response schema
- fixture-mode behavior
- live-mode behavior
- error behavior
- idempotency expectations where applicable

## Verification Requirements For Integrations

Before wiring the full controller loop, the project needs targeted verification scripts for:

- config validation
- Airtable authentication
- Airtable table existence
- HubSpot authentication
- HubSpot custom property existence
- Gmail authentication
- Gmail draft creation in a safe test path
- sample Airtable read
- sample HubSpot read
- sample HubSpot writeback
- sample Airtable trace write

## Operational Logging Requirements

The system should log enough structured data to debug real integrations without reading raw provider logs.

Minimum integration log fields:

- `service`
- `operation`
- `mode`
- `case_id`
- `status`
- `duration_ms`
- `error_code`
- `retry_count`
- `request_id`

Sensitive values such as access tokens, full email bodies, and secrets must not be written to logs.

## Open Product And Integration Decisions

These decisions are still intentionally open and should not be guessed in code without confirmation:

- final HubSpot mapping for `lifecyclestage`
- final HubSpot mapping for `hs_lead_status`
- whether HubSpot should be seeded immediately or only used for writeback and lookups
- whether Gmail integration should be Gmail API only
- exact duplicate-handling behavior for conflicting contact or company matches
- exact manual-review policy for partnership-style inbound requests

## Default Engineering Stance

Unless later requirements override this, implementation should assume:

- Gmail API is preferred over IMAP or SMTP
- imports support dry-run by default
- fixture mode is available in all environments
- live mode requires explicit credentials and config validation
- integration wrappers are plain code modules, not a heavyweight agent framework

## Acceptance Checklist For Setup Phase

The integration setup phase is only complete when all of the following are true:

- environment variables are documented
- config validation exists
- Airtable schema mapping is documented
- HubSpot property mapping is documented
- Gmail draft flow is documented
- seed import path exists for Airtable
- fixture mode runs without real credentials
- live mode can authenticate to each real service
- at least one sample lookup succeeds against each required service
- at least one sample write succeeds for:
  - HubSpot writeback
  - Gmail draft creation
  - Airtable action trace logging

## Current Scaffold Status

What exists now:

- fixture-mode integration wrappers for Airtable, HubSpot, and Gmail
- config loading from environment and optional `.env`
- seed import preview CLI
- integration verification CLI

What is still stubbed:

- live Airtable writes
- live HubSpot writes
- live Gmail draft creation
- real provider HTTP clients and OAuth refresh logic

## Current Verification Commands

- `python3 -m compileall triage_agent scripts`
- `python3 scripts/verify_integrations.py`
- `python3 scripts/import_seed_data.py --service all`

These commands currently pass in fixture mode and should remain part of the working baseline.

## Non-Goals And Restraints

To keep the project aligned with the PRD, these should remain out of scope unless intentionally added later:

- autonomous follow-up sequences
- enrichment vendors
- vector databases or retrieval systems
- multi-agent orchestration
- always-on background operations
- custom model training
