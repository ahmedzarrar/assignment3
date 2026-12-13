pipeline {
    agent any

    environment {
        // CHANGE: your GitHub username and the name of your test repo
        TEST_REPO = 'https://github.com/YOUR_GITHUB_USERNAME/studyplanner-a3-tests.git'
    }

    stages {
        stage('Get committer email') {
            steps {
                script {
                    // Taken from the commit that triggered the build; nothing hard-coded
                    env.COMMITTER_EMAIL = sh(
                        script: 'git log -1 --pretty=format:%ae',
                        returnStdout: true
                    ).trim()
                    echo "Commit author email: ${env.COMMITTER_EMAIL}"
                }
            }
        }

        stage('Deploy app') {
            steps {
                sh 'docker compose up -d --build'
                sh '''
                    for i in $(seq 1 30); do
                        if curl -fs http://localhost:8000/health; then echo; exit 0; fi
                        sleep 2
                    done
                    echo "App did not become healthy"
                    docker compose logs --tail=50
                    exit 1
                '''
            }
        }

        stage('Fetch test code') {
            steps {
                dir('tests-repo') {
                    git url: env.TEST_REPO, branch: 'main'
                }
            }
        }

        stage('Run Selenium tests (Docker)') {
            steps {
                sh '''
                    rm -rf results && mkdir -p results
                    docker build -t sp-tests tests-repo
                    docker run --rm --shm-size=1g --network sp-net \
                        -e BASE_URL=http://sp-web:5000 \
                        -v "$WORKSPACE/results:/results" sp-tests
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'results/report.xml'
            script {
                if (env.COMMITTER_EMAIL) {
                    emailext(
                        to: env.COMMITTER_EMAIL,
                        subject: '[$BUILD_STATUS] $PROJECT_NAME #$BUILD_NUMBER - Selenium test results',
                        mimeType: 'text/plain',
                        attachmentsPattern: 'results/report.xml',
                        body: '''Build: $PROJECT_NAME #$BUILD_NUMBER
Result: $BUILD_STATUS
Tests total: ${TEST_COUNTS,var="total"}
Passed: ${TEST_COUNTS,var="pass"}
Failed: ${TEST_COUNTS,var="fail"}
Skipped: ${TEST_COUNTS,var="skip"}

${FAILED_TESTS}

Console: $BUILD_URL/console
'''
                    )
                } else {
                    echo 'No committer email found; skipping email.'
                }
            }
        }
    }
}
