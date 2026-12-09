# Demo Runbook (20 min live)

**Story:** "Moving ~30,000 Jenkins jobs and hybrid ADO pipelines to GitHub Actions isn't a 1-to-1 YAML translation. Devin first analyzes across Jenkins and ADO to find what still runs, distils each job into step-by-step specs to surface commonality, wraps high-load integrations like Artifactory and Checkmarx in hardened reusable components, and proves the new behavior before scaling out."

## 0. Before the call
* Run `make all` to refresh `migration/scope/INVENTORY.md`, `migration/evidence/artifactory_proof.json`, and `reports/index.html`.
* Open `reports/index.html` in a browser tab and have `legacy/` and `.github/` open in your IDE.

## 1. The hybrid legacy estate (3 min)
* Show `legacy/ado/pipelines/ado-underwriting-ci.yml` → `legacy/jenkins/jobs/underwriting-rules-engine/Jenkinsfile` → `legacy/ado/pipelines/ado-underwriting-uat-gate.yml`: **ADO calling Jenkins calling ADO** (3-hop ping-pong).
* Show `legacy/jenkins/jobs/claims-bundle-packager/Jenkinsfile`: **the 50-artifact Artifactory rollback loop** (no timeout, no retry, no cache; wipes `staging/` on #49 failure).
* Mention `legacy/jenkins/jobs/pet-quotes-build/Jenkinsfile` (Checkmarx silently bypassed with `|| true`) and `broker-portal-legacy-bb/Jenkinsfile` (dead Bitbucket-era job).

## 2. Discover, distil specs & deduplicate (4 min)
* Run `make discover` live, then open `migration/scope/INVENTORY.md`.
* Highlight the three takeaways:
  1. **29.4% retired immediately** (5 of 17 items are dead/Bitbucket-era/orphaned — never migrate waste).
  2. **Step-by-step spec distillation finds hidden commonality**: `claims-settlement-api` uses a Groovy shared lib + `jfrog rt u` + ADO REST, while the 4 quote jobs use `runCxConsole.sh` + `curl` + `az pipelines run` — yet their distilled specs (`migration/specs/`) share the **exact same capability signature**, collapsing 5 pipelines into 1 reusable workflow (80% reduction).
  3. **Integration sprawl quantified**: 4 different Artifactory implementations and 3 different Checkmarx implementations across 12 active pipelines.

## 3. Target reusable GitHub Actions design (5 min)
* Show `.github/actions/artifactory-fetch/action.yml` + `fetch.py`: per-item timeout, exponential backoff retry, `actions/cache`, and partial-resume (never rolls back items 1–48).
* Show `.github/actions/checkmarx-scan/action.yml`: standardized policy gate, zero `|| true` bypasses.
* Show `.github/workflows/reusable-java-service.yml` alongside `.github/workflows/motor-quotes.yml` (15 lines) and `.github/workflows/underwriting-end-to-end.yml` (collapses the 3-hop ADO ↔ Jenkins ↔ ADO chain into a single native GHA workflow with a GitHub Environment gate).

## 4. Live Artifactory #49 failure proof (4 min)
* Run `make prove-artifactory` live (~1 second against the local mock HTTP server where `#49` returns HTTP 503 twice):
  * **Legacy Jenkins rollback:** `148 HTTP reqs | 2 rollbacks | 96 wasted downloads`
  * **Target GHA (cold run):** `52 HTTP reqs | 0 rollbacks | 0 wasted downloads (-64.9% load)`
  * **Target GHA (warm cache):** `0 HTTP reqs | 0 rollbacks | 50 cache hits (-100% load)`
* Run `make validate` to show automated policy enforcement across all 10 workflows and 3 composite actions.

## 5. Executive report & scaling to ~30,000 jobs (4 min)
* Switch to `reports/index.html`:
  * Filter the estate table by **Retire**, **Consolidate**, **Re-architect**.
  * Click any row to open its distilled step-by-step spec drawer.
  * Walk through Section 4 (**Walk → Jog → Run**): codifying the pattern in `.devin/skills/migrate-cicd-unit/SKILL.md` and fanning out parallel Devin sessions per wave via `.devin/skills/migrate-estate/workflow.py`.

## Honest limits to state upfront
* The Artifactory proof runs against a local mock HTTP server; in Aviva's environment the same `artifactory-fetch` action points at real Artifactory and GitHub Actions cache.
* Checkmarx SAST runs in dry-run mode locally when the `cx` CLI isn't installed; in GitHub Actions it invokes Checkmarx One with SARIF upload.
* This 17-item slice proves cross-system analysis, spec distillation, reusable component design, and resilience — not a full 30,000-job migration on day one.
