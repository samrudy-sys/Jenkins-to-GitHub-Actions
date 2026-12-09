# Distilled Step-by-Step Pipeline Specifications

Normalized capability specifications distilled from Jenkinsfiles, Freestyle XMLs, and ADO YAML pipelines.

## `jenkins:actuarial-csv-export-2023` (RETIRE)
- Source: `legacy/jenkins/jobs/actuarial-csv-export-2023/config.xml` | Format: `freestyle-xml`
- Capability signature: `scm:checkout -> build:python2`
  1. **scm:checkout** (`git-bitbucket-legacy`): References retired Bitbucket Server (bitbucket.aviva.internal)
  2. **build:python2** (`python2`): Executes python2 batch script

## `jenkins:broker-portal-legacy-bb` (RETIRE)
- Source: `legacy/jenkins/jobs/broker-portal-legacy-bb/Jenkinsfile` | Format: `declarative-jenkinsfile`
- Capability signature: `scm:checkout -> build:npm -> deploy:ssh`
  1. **scm:checkout** (`git-bitbucket-legacy`): References retired Bitbucket Server (bitbucket.aviva.internal)
  2. **build:npm** (`npm`): Installs and builds Node.js app
  3. **deploy:ssh** (`scp`): Copies build output via raw scp to legacy host

## `jenkins:claims-bundle-packager` (RE-ARCHITECT)
- Source: `legacy/jenkins/jobs/claims-bundle-packager/Jenkinsfile` | Format: `scripted-jenkinsfile`
- Capability signature: `scm:checkout -> artifact:fetch_batch -> artifact:publish`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **artifact:fetch_batch** (`raw-curl-loop-rollback`): Sequentially downloads 50 artifacts from Artifactory (raw-curl-loop-rollback)
  3. **artifact:publish** (`raw-curl`): Publishes build artifact to Artifactory (raw-curl)

## `jenkins:claims-settlement-api` (CONSOLIDATE)
- Source: `legacy/jenkins/jobs/claims-settlement-api/Jenkinsfile` | Format: `declarative-jenkinsfile`
- Capability signature: `scm:checkout -> build:maven -> sast:checkmarx -> artifact:publish -> trigger:ado`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:maven** (`maven`): Builds and tests Java service with Maven
  3. **sast:checkmarx** (`shared-groovy-lib`): Runs Checkmarx SAST (shared-groovy-lib) for project GI-Claims-Settlement
  4. **artifact:publish** (`jfrog-cli-v1`): Publishes build artifact to Artifactory (jfrog-cli-v1)
  5. **trigger:ado** (`ado-rest-api`): Triggers ADO pipeline 'ado-claims-deploy' via REST API

## `jenkins:home-quotes-build` (CONSOLIDATE)
- Source: `legacy/jenkins/jobs/home-quotes-build/Jenkinsfile` | Format: `declarative-jenkinsfile`
- Capability signature: `scm:checkout -> build:maven -> sast:checkmarx -> artifact:publish -> trigger:ado`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:maven** (`maven`): Builds and tests Java service with Maven
  3. **sast:checkmarx** (`cx-cli-v1`): Runs Checkmarx SAST (cx-cli-v1) for project GI-Home-Quotes
  4. **artifact:publish** (`raw-curl`): Publishes build artifact to Artifactory (raw-curl)
  5. **trigger:ado** (`az-cli`): Triggers ADO pipeline 'ado-motor-release' via az pipelines run

## `jenkins:motor-quotes-build` (CONSOLIDATE)
- Source: `legacy/jenkins/jobs/motor-quotes-build/Jenkinsfile` | Format: `declarative-jenkinsfile`
- Capability signature: `scm:checkout -> build:maven -> sast:checkmarx -> artifact:publish -> trigger:ado`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:maven** (`maven`): Builds and tests Java service with Maven
  3. **sast:checkmarx** (`cx-cli-v1`): Runs Checkmarx SAST (cx-cli-v1) for project GI-Motor-Quotes
  4. **artifact:publish** (`raw-curl`): Publishes build artifact to Artifactory (raw-curl)
  5. **trigger:ado** (`az-cli`): Triggers ADO pipeline 'ado-motor-release' via az pipelines run

## `jenkins:motor-quotes-build-copy-backup` (RETIRE)
- Source: `legacy/jenkins/jobs/motor-quotes-build-copy-backup/Jenkinsfile` | Format: `declarative-jenkinsfile`
- Capability signature: `scm:checkout -> build:maven -> sast:checkmarx -> artifact:publish -> trigger:ado`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:maven** (`maven`): Builds and tests Java service with Maven
  3. **sast:checkmarx** (`cx-cli-v1`): Runs Checkmarx SAST (cx-cli-v1) for project GI-Motor-Quotes
  4. **artifact:publish** (`raw-curl`): Publishes build artifact to Artifactory (raw-curl)
  5. **trigger:ado** (`az-cli`): Triggers ADO pipeline 'ado-motor-release' via az pipelines run

## `jenkins:pet-quotes-build` (CONSOLIDATE)
- Source: `legacy/jenkins/jobs/pet-quotes-build/Jenkinsfile` | Format: `declarative-jenkinsfile`
- Capability signature: `scm:checkout -> build:maven -> sast:checkmarx -> artifact:publish -> trigger:ado`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:maven** (`maven`): Builds and tests Java service with Maven
  3. **sast:checkmarx** (`cx-cli-v1`): Runs Checkmarx SAST (cx-cli-v1) for project GI-Pet-Quotes
  4. **artifact:publish** (`raw-curl`): Publishes build artifact to Artifactory (raw-curl)
  5. **trigger:ado** (`az-cli`): Triggers ADO pipeline 'ado-motor-release' via az pipelines run

## `jenkins:policy-docs-batch` (MIGRATE)
- Source: `legacy/jenkins/jobs/policy-docs-batch/config.xml` | Format: `freestyle-xml`
- Capability signature: `scm:checkout -> build:python3 -> artifact:fetch_batch -> trigger:jenkins`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:python3** (`python3`): Executes python3 batch script
  3. **artifact:fetch_batch** (`wget-loop`): Sequentially downloads 12 artifacts from Artifactory (wget-loop)
  4. **trigger:jenkins** (`jenkins-build-trigger`): Triggers downstream Jenkins job 'claims-bundle-packager'

## `jenkins:temp-hotfix-claims-poc` (RETIRE)
- Source: `legacy/jenkins/jobs/temp-hotfix-claims-poc/Jenkinsfile` | Format: `scripted-jenkinsfile`
- Capability signature: `scm:checkout -> build:maven -> deploy:ssh`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:maven** (`maven`): Builds and tests Java service with Maven
  3. **deploy:ssh** (`scp`): Copies build output via raw scp to legacy host

## `jenkins:travel-quotes-build` (CONSOLIDATE)
- Source: `legacy/jenkins/jobs/travel-quotes-build/Jenkinsfile` | Format: `declarative-jenkinsfile`
- Capability signature: `scm:checkout -> build:maven -> sast:checkmarx -> artifact:publish -> trigger:ado`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:maven** (`maven`): Builds and tests Java service with Maven
  3. **sast:checkmarx** (`cx-cli-v1`): Runs Checkmarx SAST (cx-cli-v1) for project GI-Travel-Quotes
  4. **artifact:publish** (`raw-curl`): Publishes build artifact to Artifactory (raw-curl)
  5. **trigger:ado** (`az-cli`): Triggers ADO pipeline 'ado-motor-release' via az pipelines run

## `jenkins:underwriting-rules-engine` (RE-ARCHITECT)
- Source: `legacy/jenkins/jobs/underwriting-rules-engine/Jenkinsfile` | Format: `scripted-jenkinsfile`
- Capability signature: `scm:checkout -> build:gradle -> sast:checkmarx -> artifact:publish -> trigger:ado`
  1. **scm:checkout** (`git-ado`): Checks out source from Azure DevOps Git
  2. **build:gradle** (`gradle`): Builds and tests Java service with Gradle
  3. **sast:checkmarx** (`jenkins-plugin-step`): Runs Checkmarx SAST (jenkins-plugin-step) for project GI-Underwriting-Rules
  4. **artifact:publish** (`raw-curl`): Publishes build artifact to Artifactory (raw-curl)
  5. **trigger:ado** (`az-cli`): Triggers ADO pipeline 'ado-underwriting-uat-gate' via az pipelines run

## `ado:ado-claims-deploy` (MIGRATE)
- Source: `legacy/ado/pipelines/ado-claims-deploy.yml` | Format: `ado-yaml`
- Capability signature: `artifact:fetch -> deploy:environment`
  1. **artifact:fetch** (`raw-curl`): Downloads artifact from Artifactory via raw curl without retry/cache
  2. **deploy:environment** (`ado-deployment-job`): Deploys to environment 'uk-gi-claims-staging'

## `ado:ado-legacy-bitbucket-sync` (RETIRE)
- Source: `legacy/ado/pipelines/ado-legacy-bitbucket-sync.yml` | Format: `ado-yaml`
- Capability signature: `scm:checkout`
  1. **scm:checkout** (`git-bitbucket-legacy`): References retired Bitbucket Server (bitbucket.aviva.internal)

## `ado:ado-motor-release` (RE-ARCHITECT)
- Source: `legacy/ado/pipelines/ado-motor-release.yml` | Format: `ado-yaml`
- Capability signature: `artifact:fetch -> trigger:jenkins -> deploy:environment`
  1. **artifact:fetch** (`raw-curl`): Downloads artifact from Artifactory via raw curl without retry/cache
  2. **trigger:jenkins** (`JenkinsQueueJob@2`): Delegates execution to Jenkins job 'claims-bundle-packager'
  3. **deploy:environment** (`ado-deployment-job`): Deploys to environment 'uk-gi-staging'

## `ado:ado-underwriting-ci` (RE-ARCHITECT)
- Source: `legacy/ado/pipelines/ado-underwriting-ci.yml` | Format: `ado-yaml`
- Capability signature: `trigger:jenkins`
  1. **trigger:jenkins** (`JenkinsQueueJob@2`): Delegates execution to Jenkins job 'underwriting-rules-engine'

## `ado:ado-underwriting-uat-gate` (RE-ARCHITECT)
- Source: `legacy/ado/pipelines/ado-underwriting-uat-gate.yml` | Format: `ado-yaml`
- Capability signature: `artifact:fetch -> deploy:environment`
  1. **artifact:fetch** (`raw-curl`): Downloads artifact from Artifactory via raw curl without retry/cache
  2. **deploy:environment** (`ado-deployment-job`): Deploys to environment 'uk-gi-underwriting-uat'
