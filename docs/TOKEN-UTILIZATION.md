# Token Utilization Analyzer v0.1

The analyzer (engine version 0.1.2, evidence schema 2.0.0) measures one selected SiYuan artifact and preserves its CSS, tokens, palette, and source catalog record. The E: Logos-And-Theming checkout is the working source. The archived production snapshot preserves its earlier implementation.

## Setup and commands

Use the existing Python 3.12+ project environment. `requirements-lock.txt` includes tinycss2 1.5.1 and webencodings; MongoDB support is optional:

```powershell
Set-Location E:\PIPELINES\Logos-And-Theming
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-mongo-lock.txt
```

An installed package provides `apt-token-utilization`; the existing environment can also invoke its module directly:

```powershell
# Resolve actual CSS/token filenames and verify hashes through the run inventory.
.\.venv\Scripts\python.exe -m apt_theme.utilization --run E:/THEME-OUTPUTS/gen-two/apt-Clojure --token primary

# Analyze explicit files, without importing or connecting to the MongoDB driver.
.\.venv\Scripts\python.exe -m apt_theme.utilization --css E:/THEME-OUTPUTS/gen-two/apt-Clojure/siyuan/theme.css --tokens E:/THEME-OUTPUTS/gen-two/apt-Clojure/siyuan/apt-clojure-siyuan-tokens.json --artifact-id gen-two:apt-Clojure:siyuan --output E:/EVALUATIONS/clojure-utilization-review

# Read one embedded catalog artifact. Only --write-mongo enables derived writes.
.\.venv\Scripts\python.exe -m apt_theme.utilization --mongo-artifact gen-two:apt-Clojure:siyuan --write-mongo --json

# Compare an earlier result with current inputs, analyzer, parser, and profile.
.\.venv\Scripts\python.exe -m apt_theme.utilization --run E:/THEME-OUTPUTS/gen-two/apt-Clojure --check-freshness E:/EVALUATIONS/production/token-utilization-v0.1/clojure/analysis.json
```

Report destinations must be fresh and outside the selected source run/artifact directory. They contain the complete `analysis.json` and a readable `report.md`; `--token` narrows the readable report and JSON envelope's `selected_token`, while keeping the full analysis available. JSON stdout is one CTS envelope, diagnostics use stderr, and exits are 0 for completed analysis (including completed_with_limitations), 1 for processing failure, and 2 for argument errors. Local reports are written before optional database persistence and survive database failures.

`--artifact-id` is optional for standalone files and required when persisting an otherwise unidentified local pair. `--run` infers catalog identity only from `gen-one`/`gen-two` parent directories; use an explicit identity elsewhere. Catalog generation and artwork identity remain separate: `gen-two:apt-Clojure:siyuan` retains the recorded `apt` artwork prefix.

## Library and evidence contract

```python
from apt_theme.utilization import analyze
from apt_theme.utilization.inputs import load_files, load_run, from_document

result = analyze(load_run("output/gen-two/apt-Clojure"))
```

`analyze(AnalysisInput)` loads its packaged target profile, connects to no database, and returns a deterministic JSON-compatible record. Only the input adapters read source artifacts. Runtime code requires tinycss2, not jsonschema; schema validation is part of verification.

The packaged machine contract is `apt_theme/utilization/data/analysis.schema.json`, JSON Schema Draft 2020-12, version 2.0.0. `apt_theme/utilization/data/siyuan-profile.json` records the 38 recognized native variables, its SiYuan 3.8.9 contract provenance, and the exporter source hash. Update and version that frozen profile deliberately when the exporter contract changes; unknown `--b3-*` names are not automatically accepted as native sinks.

The report preserves every semantic name independently, even when several names share a color. It includes declaration occurrences, syntactic references, dependency edges, declared alias mappings, source locations, conditions/layers, and token findings. CSS locations are one-based; JSON metadata uses JSON pointers with no invented line number. All graph IDs refer to records in the same analysis. Each token has one shortest witness per reachable consumer and fallback state; the full edge set retains alternative routes without enumerating exponentially many paths.

Findings can coexist: `local_consumer_path`, `external_mapping`, `orphan_candidate`, `no_direct_reference`, `missing_definition`, `unresolved_reference`, `cycle`, `potential_shadowing`. A token is never labeled unused merely for lacking a direct reference.

Important interpretation limits:

- Local and native paths are **static candidates**. They do not establish DOM matches, inheritance, active fallback branches, effective cascade, native consumption, or visual suitability.
- Fallback references remain distinct from primary references, including nested and empty fallbacks. Cycles include fallback edges; cross-context cycles are explicitly unverified candidates.
- `shadowed_by` records importance/source-order precedence only within identical selector, condition and layer contexts. Superseded custom-property definitions are excluded from candidate edges. Ordinary property consumers remain candidates because the parser cannot validate every overriding property's value. Cross-selector or cross-condition overlap is never resolved as a runtime fact.
- Imports are not fetched. Unsupported at-rules, nested selector expansion, malformed constructs, and unverified declared mappings produce explicit scoped limitations. The run completes successfully; affected findings carry reduced confidence without invalidating unrelated token evidence.
- All `var()` metrics count parsed declaration-value expressions, excluding comments, strings, and unprocessed at-rule contents. `unique_colors` counts case-normalized token HEX strings; it is not a perceptual diversity metric.
- Runtime measurements are `null`, with `runtime.status = not_tested`; color reuse and collisions do not receive a quality score.

## Completeness, findings and limitations (schema 2.0.0)

Document and token `completeness` objects are independent of their findings. Both expose `status` (`completed` or `completed_with_limitations`), `static_graph_complete`, `native_profile_complete`, and `runtime_status`. Findings alone never make an analysis incomplete. Runtime coverage remains unmeasured, even when the static inventory is complete.

`static_graph_complete` describes extraction of the supplied CSS dependency graph. Unsupported subtrees and unresolved imports can leave gaps. Nested selectors may be fully inventoried while selector interpretation remains limited. `native_profile_complete` means all encountered native-like variables are recognized by the frozen profile; it does not claim a complete SiYuan application inventory or verified native consumption.

Document and token `limitations` are separate structured arrays. Each limitation has an ID, kind, message, evidence, an impact list, and a scope (declarations, variables, or artifact-wide). Unknown import contents form an artifact-wide gap. Identifiers found in unsupported AST subtrees and declaration-local diagnostics scope other gaps to related tokens, including upstream dependencies. This is conservative association, not proof that unsupported CSS applies at runtime.

Each finding and consumer path includes `confidence` (`static_evidence` or `limited_static_evidence`) and `limitation_ids`. Missing imports lower confidence in absence/resolution claims; observed reference paths remain evidence. A nested-selector limitation affects its own consumer paths. Path-level confidence remains visible when a token has both limited and unaffected consumers. Runtime-only limitations do not weaken evidence that a native assignment or CSS reference exists.

For example, Clojure's document completes with a complete static graph and native profile while runtime remains not tested. Its orphan candidate `primary_subdued` has `limitations: []`, token completeness `completed`, and finding confidence `static_evidence`. Orphan status is still a static investigation finding, not a runtime unused assertion.

The former blanket `incomplete_analysis` finding is removed. Schema 2.0.0 requires independent token completeness/limitations and per-finding/path confidence, so consumers of schema 1.0.0 must update explicitly. Historical reports and MongoDB revisions remain unchanged; analyzer-version freshness checks mark earlier analyses stale. CLI argument and exit-code contracts are unchanged.

## MongoDB and reproducibility

The adapter reads `chromatic_atlas.theme_artifacts` and writes only to `chromatic_atlas.theme_utilization`. The connection URI comes from `MONGODB_URI`, with `mongodb://127.0.0.1:27018` as the Visual Engineering default. Install the `mongo` package extra or the optional lock file where database access is needed.

The revision `_id` hashes artifact ID, input fingerprint, analyzer version, parser version, and profile hash. Input fingerprints include ordered logical stylesheet filenames and exact byte hashes, token filename, and a canonical token-JSON digest: UTF-8, sorted keys, compact separators, Unicode retained, no NaN. Token JSON whitespace or object-key order alone does not create an analytical revision; output token/alias ordering is normalized too. Raw token-file hashes remain separate provenance; embedded MongoDB JSON cannot verify original token-file formatting.

Writes use `_id`'s existing unique index and `$setOnInsert`, preserving older revisions and making repetitions idempotent. Read-back verifies analytical contents. If equivalent normalized inputs have different raw-token provenance, the first stored `source_evidence` is retained; a caller's local report keeps its own provenance. Freshness compares current input, analyzer, parser, and profile fingerprints without editing any source or historical analysis.

## Validation and recovery

`tests/fixtures/utilization/clojure/fixture.json` identifies exact copied source hashes. The fixture contains only the existing stylesheet and token JSON plus that receipt. Synthetic cases cover aliases, cycles, fallbacks, missing variables, case sensitivity, conditions/layers, overrides, native mappings, malformed constructs, source guards, idempotency, staleness, error handling, scoped confidence, successful limited analyses, and one source token branching through two aliases to two independent consumers/reference chains.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_utilization.py -v
```

Acceptance evidence is under `evidence/token-utilization-v0.1/`: `acceptance.json`, the complete Clojure report and analysis, test log, and selected-run source hashes. The measured result is 62 tokens, 35 colors, 28 directly referenced tokens, 27 tokens with local consumer candidates, 14 with native mappings, 34 orphan candidates, and zero unresolved references. Counts overlap; they are separate dimensions.

The focused 71-test selection includes utilization, SiYuan, generation/import pipeline, artifact naming and converter suites. Isolated-wheel verification checks packaged schema/profile resources and file analysis with MongoDB imports blocked. Live acceptance repeats the derived upsert, reads it back through library and CLI, and checks the source document plus all 357 selected Clojure run files remain unchanged. Native SiYuan runtime acceptance remains unperformed.

To recover, retain any desired reports and historical database revisions, then remove only the analyzer's explicit code/configuration additions if rolling back. Themes and `theme_artifacts` need no restoration from analyzer operations. A source change creates a new analysis revision rather than replacing the old one. No automatic cleanup, collection-wide batch operation, regeneration, installation, publication, website change, or synchronization with the CTS copy is part of this command.

## Gen-One versus Gen-Two comparison

The separate read-only `tools/compare_siyuan_utilization.py` utility runs all 104 SiYuan artifacts through this unchanged analyzer and preserves per-artifact fractions, semantic-family groups, scoped limitations and reproducibility snapshots. [Comparison contract](SIYUAN-UTILIZATION-COMPARISON.md); [measured report](../evidence/siyuan-utilization-comparison-2026-11-19/report.md). This expands the next milestone without changing the selected-artifact CLI or its MongoDB write gate.
