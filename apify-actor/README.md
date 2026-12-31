# LATAM AI Training & Remote Jobs Extractor (Apify Actor)

> **Status:** Ready for internal review. **Not published** — awaiting Cassiel's approval and Apify account setup.

This Apify Actor packages the verified, normalized AI training and remote job feed from **TrabajaIA** (`empleos-ia-latam`) into a clean, schema-validated JSON dataset suitable for market research, talent sourcing, and automation workflows.

## Output Schema

Each dataset item is validated against the normalized contract:

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | `string` | Stable role identifier |
| `title` | `string` | Role title |
| `platform_id` | `string` | Normalized platform slug |
| `platform` | `string` | Platform display name |
| `category` | `string` | Role category (e.g., `eval`, `coding`, `multimodal`, `general`) |
| `pay` | `string` | Published pay range string |
| `countries` | `array<string>` | Eligible LATAM country codes when specified |
| `location` | `string` | Location / remote eligibility summary |
| `url` | `string` | Canonical listing URL on TrabajaIA or official apply URL |
| `verified_date` | `string` | Last verification date (`YYYY-MM-DD`) |

## Input Parameters

- `countries` (`string[]`): Filter by ISO country codes (`MX`, `CO`, `AR`, `CL`, `PE`).
- `minHourlyPayUsd` (`number`): Minimum published hourly rate in USD.
- `limit` (`integer`): Maximum number of records to output (default `200`).

## Local Dry-Run (No Apify Account Required)

```bash
python3 apify-actor/src/main.py
```

When run outside Apify, it reads `data/roles.json` from the repository root, validates every item, and prints a summary plus sample JSON to stdout.
