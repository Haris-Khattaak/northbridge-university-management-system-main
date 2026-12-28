pipeline {
    agent any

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
    }

    post {
        success {
            echo 'Northbridge pipeline completed successfully.'
        }
        failure {
            echo 'Northbridge pipeline failed. Check the console output.'
        }
    }
}