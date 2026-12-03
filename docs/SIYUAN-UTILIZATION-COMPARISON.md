# SiYuan utilization comparison

This bounded comparison runs the existing analyzer against the live Gen-One/Gen-Two SiYuan catalog and writes local evidence. It does not regenerate themes, change CSS/tokens/palettes, or write MongoDB collections. The selected-artifact analyzer remains version 0.1.2 / schema 2.0.0; the comparison format is independently versioned 1.0.0.

## Run and inspect

From `E:\PIPELINES\Logos-And-Theming`:

```powershell
.\.venv\Scripts\python.exe tools\compare_siyuan_utilization.py --output E:/EVALUATIONS/siyuan-comparison-new
```

Use a fresh destination outside generated theme outputs. The default expected cohort size is 104. Use `--expected-count` to acknowledge a changed collection size. `--local-output-root` defaults to `E:/THEME-OUTPUTS`. Catalog access uses the optional MongoDB driver and `MONGODB_URI`. The comparison reads the generation from `theme.generation`.

The query selects `theme.target = siyuan` and `theme.generation` in `gen-one`, `gen-two`. Duplicate IDs or unexpected cohort size fail before saving results. Each record receives an analysis or an explicit error; failures are never converted into zero utilization. A partial comparison exits 1 and excludes failed artifacts from measured denominators while retaining their IDs/errors and the complete source snapshot. A successful comparison exits 0.

The saved [2026-11-19 report](E:/EVALUATIONS/production/siyuan-utilization-comparison-2026-11-19/report.md) covers 63 Gen One and 41 Gen Two artifacts. All 104 have 62 emitted semantic tokens under a configured budget of 64 and share the same 34 named orphan candidates. Their per-theme rates are local candidates 27/62 (43.5%), external mappings 14/62 (22.6%), orphan candidates 34/62 (54.8%), and tokens carrying scoped limitations 28/62 (45.2%).

## Metrics and grouping contract

Each row preserves raw counts, the actual semantic-token denominator, and numeric fractions. The configured budget is metadata, never a denominator. Pooled generation rates divide summed counts by summed semantic tokens; per-theme mean, minimum and maximum fractions remain available. Local and external categories overlap and must not be added as disjoint coverage. An orphan token is selected from the analyzer's `orphan_candidate` finding, not inferred solely from missing direct references.

The limitation rate is unique tokens with at least one scoped limitation divided by all semantic tokens. Document limitation categories remain separately listed. Static-graph gaps, native-profile gaps and limited-confidence orphan counts remain separate metrics. Runtime not tested is not measured zero runtime coverage.

Grouping uses the generator's explicit base-role vocabulary:

| Family | Base roles |
|---|---|
| surface | background, panel, elevated, border |
| text | foreground, muted |
| accent | primary, secondary |
| selection | selection, selection_text |
| status | warning, error, success, info |
| syntax | keyword, string, number, function, type, operator, constant, comment |

The variant dimension separates base, hover, pressed, subdued, on_panel and on_elevated tokens; base-role grouping is also retained. `selection_text` stays a base selection role. Unknown future roles enter an explicit `other` family. Each dimension independently partitions tokens; dimensions must not be added together. Family output retains within-family orphan rates, orphan counts normalized to all semantic tokens, and each family's share of all orphan instances.

In this collection, each theme's 34 orphans comprise 14 syntax, 12 status, 6 accent and 2 text tokens. All 11 on_elevated variants and all 6 subdued variants are orphan candidates. This supports a common mapping/vocabulary pattern across the SiYuan target. It does not establish intentional reservation or runtime non-use; named token counts are also not distinct unused color counts.

## Evidence and recovery

- `report.md`: compact cohort/family/variant comparison with a collapsible per-artifact table.
- `comparison.csv`: all per-theme counts, denominators, fractions, completeness and limitation categories.
- `families.csv`: generation-specific and combined family/base-role/variant partitions.
- `orphans.csv`: every orphan instance with semantic grouping, finding confidence and limitation IDs.
- `comparison.json`: reviewed measurements, definitions, token recurrence, generation aggregates and source query.
- `sources.json`: document hashes, analyzer input fingerprints and exact local CSS/token-file hashes.
- `analyses.jsonl.gz`: full schema-2 analyses; `artifacts.jsonl.gz`: exact source catalog records. Both gzip archives have deterministic timestamps.
- `acceptance.json` and `tests.log`: independent reconciliation, schema checks, source preservation and regression results.

All 104 source documents and 208 local CSS/token input files matched the catalog and remained unchanged. The prior analyzer implementation hashes matched exactly; no analyzer behavior changed for this milestone. Static graphs and native profiles are complete for all 104 inputs, with the same missing runtime/cascade/native-application evidence as the single-theme baseline.

The nine comparison tests cover unequal token counts, pooled versus mean rates, overlapping local/native categories, family reconciliation, generation/artwork distinctions, scoped limitation denominators, explicit failures and fresh-output/source-path guards. Existing focused analyzer, SiYuan, pipeline, naming and converter suites run alongside them.

Recovery requires retaining or removing only the chosen comparison evidence directory. Sources and database collections require no restoration from this read-only utility. Re-run into a new directory to preserve prior evidence. Parent registrations, project identity, lifecycle, exporter contracts and release state are unchanged; no extended root/portfolio record needs a feature-registration change.
