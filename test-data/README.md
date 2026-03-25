# Inbound Triage Agent Test Data

This folder contains deterministic synthetic data for validating the inbound triage agent described in the PRD.

## Layout

- `generated/companies.csv` and `generated/companies.json`
  - 60 seeded companies matching the PRD distribution.
- `generated/contacts.csv` and `generated/contacts.json`
  - 120 seeded contacts linked to the company set.
- `generated/inbound_cases.csv` and `generated/inbound_cases.json`
  - 80 gold-label inbound requests for route evaluation.
- `generated/eval_cases.json`
  - Per-case expectations for route, allowed outcomes, drafting, and writeback checks.
- `generated/tool_fixtures.json`
  - Deterministic lookup fixtures for CRM, company-profile, prior-interaction, and existing-customer checks.
- `generated/policies.json`
  - Route definitions, blocked domains, excluded roles, and the expected CRM writeback contract.
- `generated/summary.json`
  - Count-level sanity checks for the generated corpus.
- `route_labeling_guide.md`
  - Labeling rules for humans reviewing or extending the dataset.
- `schemas/*.json`
  - Schema references for the main data artifacts.
- `scripts/generate_test_data.py`
  - Deterministic generator for all test data in `generated/`.

## Defaults Chosen

- Company, contact, and case counts follow the PRD exactly.
- Expected HubSpot native fields such as `lifecyclestage` and `hs_lead_status` are left configurable.
  - The generated expectations assert the custom AI writeback contract now and leave native stage/status mapping open until you decide it.
- `acceptable_routes` defaults to a single expected route for deterministic evaluation.

## How To Regenerate

```bash
python3 test-data/scripts/generate_test_data.py
```

## Route Distribution

- `SALES_FASTTRACK`: 20
- `SALES_STANDARD`: 15
- `NURTURE`: 10
- `SUPPORT`: 10
- `REJECT`: 10
- `SPAM`: 10
- `ESCALATE`: 5
