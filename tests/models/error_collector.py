import time
from pathlib import Path

import allure  # 只保留 allure 支持

# 获取当前文件所在目录（即 tests/models/）
CURRENT_DIR = Path(__file__).parent
# 获取项目根目录（假设 error_collector.py 在 tests/models/ 目录下）
PROJECT_ROOT = CURRENT_DIR.parent.parent

# 构建截图目录的绝对路径
SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
Path(SCREENSHOT_DIR).mkdir(parents=True, exist_ok=True)


def take_screenshot(page, name_prefix="error"):
    """截图并返回相对路径"""
    timestamp = int(time.time())
    filename = f"{name_prefix}_{timestamp}.png"
    path = SCREENSHOT_DIR / filename
    page.screenshot(path=path)
    return path


class ErrorCollector:
    def __init__(self):
        self.errors = []  # 存储错误信息

    def add_error(self, message: str, page=None):
        screenshot_path = None
        if page is not None:
            try:
                # 截图并附加到 Allure
                screenshot_path = take_screenshot(page)
                allure.attach.file(screenshot_path, name=f"{message}", attachment_type=allure.attachment_type.PNG)
                message += f"\n截图路径：{screenshot_path}"
            except Exception as e:
                message += f"\n截图失败：{e}"

        self.errors.append({
            'message': message,
            'screenshot': screenshot_path
        })

    def has_errors(self):
        return len(self.errors) > 0

    def assert_all(self, request):
        if self.has_errors():
            full_message = "\n\n" + "\n\n".join([f"{e['message']}" for e in self.errors])
            raise AssertionError(full_message)
