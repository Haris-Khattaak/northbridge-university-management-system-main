pipeline {
    agent any

    environment {
        DOCKER_IMAGE = 'northbridgee/northbridge-university-management-system'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                echo 'GitHub repository downloaded successfully.'
            }
        }

        stage('Validate Project') {
            steps {
                sh '''
                    test -f run.py
                    test -f requirements.txt
                    test -f Dockerfile
                    echo "Project files verified successfully."
                '''
            }
        }

        stage('Test Docker') {
            steps {
                sh '''
                    docker --version
                    docker ps
                    echo "Docker is working inside Jenkins."
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ${DOCKER_IMAGE}:latest .
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-credentials',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASSWORD'
                )]) {
                    sh '''
                        echo "$DOCKER_PASSWORD" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push ${DOCKER_IMAGE}:latest
                        docker logout
                    '''
                }
            }
        }
    }

    post {
        success {
            echo 'Northbridge image built and pushed successfully.'
        }
        failure {
            echo 'Pipeline failed. Check the console output.'
        }
    }
}