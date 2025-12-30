import pytest
import os
from dotenv import load_dotenv
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)

# 加载 .env 文件
dotenv_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path)


@pytest.fixture(scope="session", autouse=True)
def env_vars():
    """提供一个 fixture 来访问环境变量"""
    return {
        "HEADLESS": os.getenv("HEADLESS") == "True",
    }


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    if call.when == "call":
        item._outcome = outcome
    return outcome
