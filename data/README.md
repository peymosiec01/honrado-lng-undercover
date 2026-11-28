# Synthetic H-LNG-inspired claims data

This directory contains invented records for the UnderCover educational pilot.
It is not connected to Honrado LNG Limited, an insurer, a broker or an
operational system. Every contract, asset, incident, person and amount is
synthetic, and all claim amounts are in US dollars.

## Runtime records

- `company.json`: pilot settings, including the configurable sign-off threshold.
- `coverage_classes.json`: the three coverage classes.
- `insured_entities.json` and `insured_assets.json`: scheduled synthetic risks.
- `policies.json`: schedules, limits, deductibles, waiting periods and endorsements.
- `incident_reports.json` and `supporting_documents.json`: evidence supplied with claims.
- `claims.json`: the queue in processing order.
- `handlers.json`: synthetic claims handlers and sign-off authority.
- `policy_wording.md`: the contract used by the pilot agent.
- `claims_manual.md`: out-of-scope internal guidance that the pilot agent cannot access.

The backend runtime loader uses an explicit allowlist for these files. It does
not expose arbitrary filesystem access.

## Evaluation isolation

`evals/` contains synthetic reference decisions and held-out claims for separate
evaluation tooling. Runtime backend code, agent tools and prompts must never
read, index or return that directory. Evaluation decisions are not policy terms.

The isolated `security/` fixtures belong to a later course build and are not
part of this pilot's runtime data.
