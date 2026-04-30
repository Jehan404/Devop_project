pipeline {
    agent any

    environment {
        DOCKERHUB_USER = "Jehan404"
        IMAGE_NAME = "egov-uploader"
        IMAGE_TAG = "${BUILD_NUMBER}"
        SONAR_PROJECT_KEY = "egov-uploader"
        SONAR_HOST_URL = "http://devops-sonarqube:9000"
        KUBE_NAMESPACE = "egov"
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
                withCredentials([string(credentialsId: 'sonarqube-token', variable: 'SONAR_TOKEN')]) {
                    sh '''
                        sonar-scanner \
                          -Dsonar.projectKey=${SONAR_PROJECT_KEY} \
                          -Dsonar.sources=./uploader \
                          -Dsonar.language=py \
                          -Dsonar.python.version=3 \
                          -Dsonar.host.url=${SONAR_HOST_URL} \
                          -Dsonar.login=${SONAR_TOKEN}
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
                    docker build -t ${DOCKERHUB_USER}/${IMAGE_NAME}:${IMAGE_TAG} ./uploader
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                echo '📦 Pushing Docker image to Docker Hub...'
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        echo "${DH_TOKEN}" | docker login -u "${DH_USER}" --password-stdin
                        docker push ${DOCKERHUB_USER}/${IMAGE_NAME}:${IMAGE_TAG}
                    '''
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                echo '🚀 Deploying to Kubernetes...'
                sh '''
                    kubectl create namespace ${KUBE_NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -
                    kubectl apply -n ${KUBE_NAMESPACE} -f k8s/deployment.yaml
                    kubectl apply -n ${KUBE_NAMESPACE} -f k8s/service.yaml
                    kubectl set image deployment/egov-uploader egov-uploader=${DOCKERHUB_USER}/${IMAGE_NAME}:${IMAGE_TAG} -n ${KUBE_NAMESPACE}
                '''
            }
        }

        stage('Health Check') {
            steps {
                echo '🏥 Checking if app is up...'
                sh '''
                    kubectl rollout status deployment/egov-uploader -n ${KUBE_NAMESPACE}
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