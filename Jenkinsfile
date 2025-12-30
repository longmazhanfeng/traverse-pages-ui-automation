pipeline {
    agent {
        label "aws-cn-jenkins-test-agent2"
    }

    environment {
        PYTHON_ENV = "venv"
        ALLURE_RESULTS_DIR = "allure-results"
        ALLURE_REPORT_DIR = "allure-report"
        TEST_SCRIPT = "tests/test_portal_fe.py"
        CACHE_DIR = "cache"
        SCREENSHOT_DIR = "screenshots"
    }

    stages {
        stage('Setup Virtual Environment') {
            steps {
                script {
                    echo "Setting up Python virtual environment..."
                    sh '''
                        #!/usr/bin/env bash
                        export PYENV_ROOT="$HOME/.pyenv"
                        export PATH="$PYENV_ROOT/bin:$PATH"
                        eval "$(pyenv init --path)"
                        eval "$(pyenv init -)"
                        eval "$(pyenv virtualenv-init -)"
                        pyenv install -s 3.11.9
                        pyenv global 3.11.9
                        python -m venv ${PYTHON_ENV}
                    '''
                }
            }
        }

        stage('Restore Cache or Install Dependencies') {
            steps {
                script {
                    echo "Checking for cached dependencies..."
                    if (fileExists("${CACHE_DIR}/venv_cache.tar.gz")) {
                        echo "Restoring cached venv and browsers..."
                        sh '''
                            source ${PYTHON_ENV}/bin/activate
                            tar -xzf ${CACHE_DIR}/venv_cache.tar.gz -C ${PYTHON_ENV}
                        '''
                    } else {
                        echo "Installing dependencies and browsers..."
                        sh '''
                            source ${PYTHON_ENV}/bin/activate
                            pip install --upgrade pip

                            # 安装系统依赖（Amazon Linux 2023）
                            sudo yum update -y
                            sudo yum install -y git wget unzip xorg-x11-server-Xvfb \
                                libXcomposite libXdamage libXext libXfixes libXrender libXtst \
                                libxcb libxshmfence mesa-libGL gtk3 nss alsa-lib pango \
                                atk cups glib2 libdrm libXcursor libXi libsecret gdk-pixbuf2
                            # 中文字体
                            sudo yum install -y dejavu-sans-fonts liberation-serif-fonts liberation-sans-fonts

                            # 安装 Python 依赖
                            pip install -r requirements.txt

                            # 安装 Playwright 浏览器
                            PLAYWRIGHT_SKIP_DOWNLOAD_HOST_CHECK=1 playwright install chromium --force

                            # 缓存 venv 和浏览器
                            mkdir -p ${CACHE_DIR}
                            tar -czf ${CACHE_DIR}/venv_cache.tar.gz -C ${PYTHON_ENV} .
                        '''
                    }
                }
            }
        }

        stage('Prepare Directories') {
            steps {
                script {
                    echo "Creating allure-results, reports and screenshots directories..."
                    sh 'mkdir -p ${ALLURE_RESULTS_DIR} ${ALLURE_REPORT_DIR} ${SCREENSHOT_DIR}'
                }
            }
        }

        stage('Run Tests with Allure') {
            steps {
                script {
                    echo "Running tests with Allure report output..."
                    sh '''
                        source ${PYTHON_ENV}/bin/activate
                        export LANG=zh_CN.UTF-8
                        export LC_ALL=zh_CN.UTF-8

                        # 执行测试并将结果写入 allure-results
                        pytest ${TEST_SCRIPT} \
                            --alluredir=${ALLURE_RESULTS_DIR} \
                            --allure-no-capture || true
                    '''
                }
            }
        }

        stage('Generate Allure Report') {
            steps {
                script {
                    echo "Generating HTML Allure report..."
                    sh '''
                        #!/usr/bin/env bash
                        export PATH="/usr/local/allure/allure-2.19.0/bin:$PATH"
                        export JAVA_HOME="/usr/lib/jvm/java-17-amazon-corretto.x86_64"
                        allure generate ${ALLURE_RESULTS_DIR} -o ${ALLURE_REPORT_DIR} --clean
                    '''
                }
            }
        }

        stage('Archive Artifacts') {
            steps {
                echo "Archiving Allure results and generated report..."
                archiveArtifacts artifacts: "${ALLURE_RESULTS_DIR}/*", allowEmptyArchive: false
                archiveArtifacts artifacts: "${ALLURE_REPORT_DIR}/**/*", allowEmptyArchive: false
                archiveArtifacts artifacts: "${SCREENSHOT_DIR}/*", allowEmptyArchive: true
            }
        }

        stage('Publish Allure Report') {
            environment {
                JAVA_HOME = tool 'JDK17'
                PATH = "$JAVA_HOME/bin:${env.PATH}"
            }
            steps {
                allure includeProperties: false, jdk: 'JDK17', results: [[path: 'allure-results']]
            }
        }
    }
}
