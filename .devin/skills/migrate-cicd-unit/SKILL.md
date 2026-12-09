---
name: migrate-cicd-unit
description: Migrate one Jenkins/ADO migration unit from migration/scope/inventory.json onto Aviva's reusable GitHub Actions workflows and composite actions, then verify guardrails.
---

# Migrate One CI/CD Unit (Jenkins + ADO → Reusable GitHub Actions)

## When to use
Use this playbook for any active item or cross-system chain listed in `migration/scope/inventory.json` (Wave 1–3). Do **not** migrate items marked `RETIRE` (Wave 0).

## Steps
1. **Inspect the distilled spec** in `migration/specs/<id>.json` and the source Jenkinsfile / Freestyle `config.xml` / ADO YAML pipeline.
2. **Collapse cross-system hops**:
   - If an ADO pipeline calls Jenkins (`JenkinsQueueJob@2`) or Jenkins calls ADO (`az pipelines run` / `_apis/pipelines`), replace the entire chain with a single native GitHub Actions workflow using GitHub `environment:` protection rules.
3. **Use reusable components — never inline bespoke integrations**:
   - **Artifactory downloads**: use `./.github/actions/artifactory-fetch` (enforces per-item timeout, exponential backoff retry, GHA cache, and partial-resume with zero full rollbacks).
   - **Artifactory uploads**: use `./.github/actions/artifactory-publish` (enforces SHA-256 checksum, timeout, and retry).
   - **Checkmarx SAST**: use `./.github/actions/checkmarx-scan` or `./.github/workflows/reusable-checkmarx-gate.yml`. Never carry over `|| true` bypasses or legacy `cx-cli` v1 `--force` flags.
   - **Standard Java/Maven/Gradle services**: call `./.github/workflows/reusable-java-service.yml` as a thin (~15-line) caller workflow.
4. **Enforce workflow guardrails**:
   - Declare least-privilege `permissions:` at workflow level.
   - Every non-caller job must define `timeout-minutes`.
5. **Verify before opening the PR**:
   - Run `make validate` and `make test`.
   - If the unit touches batch Artifactory downloads, run `make prove-artifactory` and attach the metrics to the PR description.
