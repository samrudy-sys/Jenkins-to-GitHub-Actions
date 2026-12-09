# Discovery & Consolidation Inventory — Aviva GI Platform Slice

Snapshot date: **2026-12-01** | Slice: `Aviva UK General Insurance - Policy & Claims Platform (gi-platform)`

## Executive Summary

| Metric | Count / Value |
|---|---|
| Total legacy items analyzed | **17** (12 Jenkins jobs + 5 ADO pipelines) |
| Retired / Obsolete (do not migrate) | **5** (29.4%) |
| Consolidated duplicate pipelines | **5** -> 1 reusable workflow (`reusable-java-service.yml`) |
| Re-architected (ping-pong / Artifactory rollback) | **5** |
| Active standalone migrated | **2** |
| Distinct legacy Artifactory styles found | **4** (jfrog-cli-v1, raw-curl, raw-curl-loop-rollback, wget-loop) -> **2** reusable actions |
| Distinct legacy Checkmarx styles found | **3** (cx-cli-v1, jenkins-plugin-step, shared-groovy-lib) -> **1** reusable action |

## Cross-System Dependency Graph (Legacy ADO <-> Jenkins Spaghetti)

```mermaid
graph LR
    jenkins_claims_bundle_packager["JENKINS: claims-bundle-packager"]
    jenkins_claims_bundle_packager -->|"batch-fetch x50 (raw-curl-loop-rollback)"| external_artifactory["EXT: artifactory"]
    jenkins_claims_bundle_packager -->|"publish (raw-curl)"| external_artifactory["EXT: artifactory"]
    jenkins_claims_settlement_api["JENKINS: claims-settlement-api"]
    jenkins_claims_settlement_api -->|"sast (shared-groovy-lib)"| external_checkmarx["EXT: checkmarx"]
    jenkins_claims_settlement_api -->|"publish (jfrog-cli-v1)"| external_artifactory["EXT: artifactory"]
    jenkins_claims_settlement_api -->|"jenkins->ado (REST)"| ado_ado_claims_deploy["ADO: ado-claims-deploy"]
    jenkins_home_quotes_build["JENKINS: home-quotes-build"]
    jenkins_home_quotes_build -->|"sast (cx-cli-v1)"| external_checkmarx["EXT: checkmarx"]
    jenkins_home_quotes_build -->|"publish (raw-curl)"| external_artifactory["EXT: artifactory"]
    jenkins_home_quotes_build -->|"jenkins->ado"| ado_ado_motor_release["ADO: ado-motor-release"]
    jenkins_motor_quotes_build["JENKINS: motor-quotes-build"]
    jenkins_motor_quotes_build -->|"sast (cx-cli-v1)"| external_checkmarx["EXT: checkmarx"]
    jenkins_motor_quotes_build -->|"publish (raw-curl)"| external_artifactory["EXT: artifactory"]
    jenkins_motor_quotes_build -->|"jenkins->ado"| ado_ado_motor_release["ADO: ado-motor-release"]
    jenkins_pet_quotes_build["JENKINS: pet-quotes-build"]
    jenkins_pet_quotes_build -->|"sast (cx-cli-v1)"| external_checkmarx["EXT: checkmarx"]
    jenkins_pet_quotes_build -->|"publish (raw-curl)"| external_artifactory["EXT: artifactory"]
    jenkins_pet_quotes_build -->|"jenkins->ado"| ado_ado_motor_release["ADO: ado-motor-release"]
    jenkins_policy_docs_batch["JENKINS: policy-docs-batch"]
    jenkins_policy_docs_batch -->|"batch-fetch x12 (wget-loop)"| external_artifactory["EXT: artifactory"]
    jenkins_policy_docs_batch -->|"jenkins->jenkins"| jenkins_claims_bundle_packager["JENKINS: claims-bundle-packager"]
    jenkins_travel_quotes_build["JENKINS: travel-quotes-build"]
    jenkins_travel_quotes_build -->|"sast (cx-cli-v1)"| external_checkmarx["EXT: checkmarx"]
    jenkins_travel_quotes_build -->|"publish (raw-curl)"| external_artifactory["EXT: artifactory"]
    jenkins_travel_quotes_build -->|"jenkins->ado"| ado_ado_motor_release["ADO: ado-motor-release"]
    jenkins_underwriting_rules_engine["JENKINS: underwriting-rules-engine"]
    jenkins_underwriting_rules_engine -->|"sast (jenkins-plugin-step)"| external_checkmarx["EXT: checkmarx"]
    jenkins_underwriting_rules_engine -->|"publish (raw-curl)"| external_artifactory["EXT: artifactory"]
    jenkins_underwriting_rules_engine -->|"jenkins->ado"| ado_ado_underwriting_uat_gate["ADO: ado-underwriting-uat-gate"]
    ado_ado_claims_deploy["ADO: ado-claims-deploy"]
    ado_ado_claims_deploy -->|"fetch (raw-curl)"| external_artifactory["EXT: artifactory"]
    ado_ado_motor_release["ADO: ado-motor-release"]
    ado_ado_motor_release -->|"fetch (raw-curl)"| external_artifactory["EXT: artifactory"]
    ado_ado_motor_release -->|"ado->jenkins"| jenkins_claims_bundle_packager["JENKINS: claims-bundle-packager"]
    ado_ado_underwriting_ci["ADO: ado-underwriting-ci"]
    ado_ado_underwriting_ci -->|"ado->jenkins"| jenkins_underwriting_rules_engine["JENKINS: underwriting-rules-engine"]
    ado_ado_underwriting_uat_gate["ADO: ado-underwriting-uat-gate"]
    ado_ado_underwriting_uat_gate -->|"fetch (raw-curl)"| external_artifactory["EXT: artifactory"]
```

## Estate Classification & Migration Waves

| System | Name | Runs (90d) | Disposition | Wave | Target Workflow | Key Findings |
|---|---|---:|---|---:|---|---|
| jenkins | `actuarial-csv-export-2023` | 0 | **RETIRE** | 0 | *(retire)* | Still references retired Bitbucket Server; Uses end-of-life Python 2 runtime |
| jenkins | `broker-portal-legacy-bb` | 0 | **RETIRE** | 0 | *(retire)* | Still references retired Bitbucket Server; Deploys via raw scp to hardcoded legacy server |
| jenkins | `claims-bundle-packager` | 310 | **RE-ARCHITECT** | 1 | `.github/workflows/claims-bundle-release.yml` | Fetches 50 artifacts with no timeout/retry/cache; failure on item #49 rolls back entire staging dir and restarts from #1; Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| jenkins | `claims-settlement-api` | 265 | **CONSOLIDATE** | 2 | `.github/workflows/claims-settlement-api.yml` | None |
| jenkins | `home-quotes-build` | 288 | **CONSOLIDATE** | 2 | `.github/workflows/home-quotes.yml` | Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| jenkins | `motor-quotes-build` | 412 | **CONSOLIDATE** | 2 | `.github/workflows/motor-quotes.yml` | Uses legacy cx-cli v1 with --force flag and bespoke threshold; Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| jenkins | `motor-quotes-build-copy-backup` | 0 | **RETIRE** | 0 | *(retire)* | Uses legacy cx-cli v1 with --force flag and bespoke threshold |
| jenkins | `pet-quotes-build` | 144 | **CONSOLIDATE** | 2 | `.github/workflows/pet-quotes.yml` | Checkmarx scan errors silently ignored via '|| true'; Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| jenkins | `policy-docs-batch` | 64 | **MIGRATE** | 3 | `.github/workflows/claims-bundle-release.yml` | Downloads 12 artifacts via raw wget loop without retries, timeouts, or caching |
| jenkins | `temp-hotfix-claims-poc` | 0 | **RETIRE** | 0 | *(retire)* | Deploys via raw scp to hardcoded legacy server |
| jenkins | `travel-quotes-build` | 195 | **CONSOLIDATE** | 2 | `.github/workflows/travel-quotes.yml` | Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| jenkins | `underwriting-rules-engine` | 230 | **RE-ARCHITECT** | 2 | `.github/workflows/underwriting-end-to-end.yml` | Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| ado | `ado-claims-deploy` | 245 | **MIGRATE** | 3 | `.github/workflows/claims-bundle-release.yml` | None |
| ado | `ado-legacy-bitbucket-sync` | 0 | **RETIRE** | 0 | *(retire)* | Still references retired Bitbucket Server |
| ado | `ado-motor-release` | 1039 | **RE-ARCHITECT** | 2 | `.github/workflows/reusable-java-service.yml` | Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| ado | `ado-underwriting-ci` | 230 | **RE-ARCHITECT** | 2 | `.github/workflows/underwriting-end-to-end.yml` | Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |
| ado | `ado-underwriting-uat-gate` | 208 | **RE-ARCHITECT** | 2 | `.github/workflows/underwriting-end-to-end.yml` | Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions |

## Duplicate Pattern Clusters (from Distilled Step Specs)

- **cluster-1 — Java/Maven Service + Checkmarx SAST + Artifactory Publish** (5 jobs -> 1 reusable workflow, **80.0%** reduction)
  - Signature: `scm:checkout -> build:maven -> sast:checkmarx -> artifact:publish -> trigger:ado`
  - Members: `jenkins:claims-settlement-api`, `jenkins:home-quotes-build`, `jenkins:motor-quotes-build`, `jenkins:pet-quotes-build`, `jenkins:travel-quotes-build`
  - Target: `.github/workflows/reusable-java-service.yml`

## Cross-System Ping-Pong Chains Detected

- `jenkins:home-quotes-build -> ado:ado-motor-release -> jenkins:claims-bundle-packager` (3-hop ping-pong)
- `jenkins:motor-quotes-build -> ado:ado-motor-release -> jenkins:claims-bundle-packager` (3-hop ping-pong)
- `jenkins:pet-quotes-build -> ado:ado-motor-release -> jenkins:claims-bundle-packager` (3-hop ping-pong)
- `jenkins:travel-quotes-build -> ado:ado-motor-release -> jenkins:claims-bundle-packager` (3-hop ping-pong)
- `ado:ado-underwriting-ci -> jenkins:underwriting-rules-engine -> ado:ado-underwriting-uat-gate` (3-hop ping-pong)
