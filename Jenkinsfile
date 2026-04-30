pipeline {
    agent any

    environment {
        DOCKER_IMAGE = "egov-uploader"
        DOCKER_TAG = "latest"
        SONAR_PROJECT_KEY = "egov-uploader"
    }

    stages {

        stage('Checkout') {
            steps {
                echo '📥 Pulling source code...'
                checkout scm
            }
        }

        stage('SonarQube Analysis') {
            steps {
                echo '🔍 Running SonarQube code quality scan...'
                withSonarQubeEnv('SonarQube') {
                    sh '''
                        sonar-scanner \
                          -Dsonar.projectKey=${SONAR_PROJECT_KEY} \
                          -Dsonar.sources=./uploader \
                          -Dsonar.language=py \
                          -Dsonar.python.version=3
                    '''
                }
            }
        }

        stage('Quality Gate') {
            steps {
                echo '✅ Waiting for SonarQube Quality Gate result...'
                timeout(time: 2, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                echo '🐳 Building Docker image...'
                sh '''
                    docker build -t ${DOCKER_IMAGE}:${DOCKER_TAG} ./uploader
                '''
            }
        }

        stage('Deploy with Docker Compose') {
            steps {
                echo '🚀 Deploying all services with Docker Compose...'
                sh '''
                    docker compose down || true
                    docker compose up -d --build
                '''
            }
        }

        stage('Health Check') {
            steps {
                echo '🏥 Checking if app is up...'
                sh '''
                    sleep 15
                    curl -f http://localhost:5000/ || exit 1
                '''
            }
        }
    }

    post {
        success {
            echo '🎉 Pipeline completed successfully! App is live.'
        }
        failure {
            echo '❌ Pipeline failed. Check the logs above.'
        }
    }
}