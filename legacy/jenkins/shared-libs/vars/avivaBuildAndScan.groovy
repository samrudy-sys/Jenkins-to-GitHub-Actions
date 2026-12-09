// Legacy Jenkins Shared Library: inconsistent Checkmarx + build helper
def call(Map config = [:]) {
    def tool = config.buildTool ?: 'maven'
    def cxProject = config.checkmarxProject ?: env.JOB_NAME
    def failOnHigh = config.failOnHigh != null ? config.failOnHigh : false

    if (tool == 'maven') {
        sh 'mvn -B clean verify -DskipITs'
    } else if (tool == 'gradle') {
        sh './gradlew clean check --no-daemon'
    }

    withCredentials([usernamePassword(credentialsId: 'cx-shared-lib-svc', usernameVariable: 'CX_USER', passwordVariable: 'CX_PASS')]) {
        def thresholdArg = failOnHigh ? '-High 0' : '-High 999'
        sh """
            /opt/checkmarx/runCxConsole.sh Scan \
              -ProjectName "${cxProject}" \
              -CxServer https://checkmarx.aviva.internal \
              -CxUser "${CX_USER}" -CxPassword "${CX_PASS}" \
              -LocationType folder -LocationPath . \
              -Preset "Aviva-Default" ${thresholdArg}
        """
    }
}
