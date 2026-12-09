# Jenkins + ADO → Reusable GitHub Actions Migration Proof

A narrowly scoped, runnable proof showing how Devin approaches an enterprise **Jenkins + Azure DevOps (ADO) → GitHub Actions** migration — **not** by blindly translating Jenkinsfiles into YAML, but by:

1. **Analyzing across Jenkins and ADO** (Declarative/Scripted Jenkinsfiles, Freestyle `config.xml`, Groovy shared libraries, ADO YAML pipelines, and 12-month run telemetry) to map cross-system dependencies and retire dead/obsolete work.
2. **Distilling jobs into canonical step-by-step specifications** and clustering those specs to eliminate duplication.
3. **Standardizing shared integrations (Artifactory, Checkmarx)** into hardened reusable GitHub Actions components with timeouts, retries, caching, and partial-resume.
4. **Proving resilience live** against a local mock Artifactory reproducing the 50-artifact `#49` rollback failure.

| Phase | What happens | Where |
|---|---|---|
| Discover & Distil | Parse Jenkins + ADO + run telemetry, flag dead/Bitbucket-era jobs, detect ADO ↔ Jenkins ping-pong chains, distil step specs, cluster duplicates | `tools/discover.py` → `migration/scope/INVENTORY.md`, `migration/specs/` |
| Reusable Core | Hardened composite actions (`artifactory-fetch`, `artifactory-publish`, `checkmarx-scan`) + reusable workflows (`reusable-java-service.yml`, `reusable-artifactory-bundle.yml`, `reusable-checkmarx-gate.yml`) | `.github/actions/`, `.github/workflows/` |
| Target Pipelines | Thin 15-line caller workflows + collapsed end-to-end underwriting & claims bundle workflows | `.github/workflows/{motor,home,travel,pet}-quotes.yml`, `underwriting-end-to-end.yml`, `claims-bundle-release.yml` |
| Live Proof | Local mock Artifactory reproducing #49 HTTP 503 failure: Legacy Jenkins (148 reqs, 2 rollbacks) vs. Hardened GHA (52 reqs cold / 0 reqs cached, 0 rollbacks) | `tools/prove_artifactory.py` → `migration/evidence/artifactory_proof.json` |
| Jog & Run | Codified migration playbook + wave fan-out planner for scaling across ~30,000 jobs | `.devin/skills/migrate-cicd-unit/SKILL.md`, `.devin/skills/migrate-estate/workflow.py` |
| Executive Report | Self-contained interactive HTML report with filterable estate table, click-to-inspect step specs, and proof charts | `tools/build_report.py` → `reports/index.html` |

## The fictional legacy estate (`legacy/`)
Modeled on **UK General Insurance — Policy & Claims Platform (`gi-platform`)**, containing **17 legacy items** (12 Jenkins jobs + 5 ADO YAML pipelines):
- **5 obsolete/dead items (29.4%)**: retired Bitbucket Server references, disabled jobs, orphaned POC, and a forgotten copy-backup clone.
- **5 duplicated Java/Maven pipelines**: 4 copy-pasted quote services (`motor`, `home`, `travel`, `pet`) plus `claims-settlement-api` (using a shared Groovy lib + `jfrog rt u` + ADO REST) — all distilling to the **exact same canonical capability signature** and consolidating into 1 reusable workflow (80% reduction).
- **5 cross-system 3-hop ping-pong chains**: both `ADO → Jenkins → ADO` (`ado-underwriting-ci` → `underwriting-rules-engine` → `ado-underwriting-uat-gate`) and `Jenkins → ADO → Jenkins` (`*-quotes-build` → `ado-motor-release` → `claims-bundle-packager`).
- **The Artifactory 50-artifact rollback bug**: `claims-bundle-packager` sequentially fetches 50 artifacts with no timeout, retry, or cache, wiping `staging/` and restarting from `#1` whenever `#49` fails transiently.
- **Integration sprawl**: 4 bespoke Artifactory styles (`raw-curl`, `raw-curl-loop-rollback`, `wget-loop`, `jfrog-cli-v1`) and 3 bespoke Checkmarx styles (`cx-cli-v1` with `--force` and a silent `|| true` bypass, Jenkins plugin, Groovy shared lib).

## Quick start
```bash
make all               # run discovery, Artifactory #49 proof, workflow validation, unit tests, and HTML report
make discover          # regenerate migration/scope/INVENTORY.md and migration/specs/
make prove-artifactory # run live mock Artifactory #49 fault comparison
make validate          # check all .github/workflows and .github/actions against guardrails
make report            # regenerate reports/index.html
```

See [`docs/DEMO_RUNBOOK.md`](docs/DEMO_RUNBOOK.md) for the 20-minute live demo script.
