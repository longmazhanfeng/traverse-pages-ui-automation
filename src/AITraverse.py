import json
from pathlib import Path
from browser_use import Agent
import asyncio
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from playwright.async_api import async_playwright

# 获取当前文件所在目录（test_portal_fe.py 所在目录）
ROOT_DIR = Path(__file__).parent.parent.resolve()
# 构建绝对路径
STORAGE_STATE_PATH = str(ROOT_DIR / "data" / "login_state.json")
# Load environment variables
load_dotenv()

api_key = os.getenv('DASHSCOPE_API_KEY')
base_url = os.getenv('BASE_URL')

llm = ChatOpenAI(
    model="qwen-turbo",
    api_key=api_key,
    base_url=base_url,
)


# 部分按钮识别不出来，无法自动化
async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=False)
        try:
            with open(STORAGE_STATE_PATH, 'r') as f:
                storage_state = json.load(f)
            local_context = await browser.new_context(storage_state=storage_state)
            page = await local_context.new_page()
        except json.JSONDecodeError:
            # 抛出异常
            print(f"JSONDecodeError: 文件 {STORAGE_STATE_PATH} 内容为空或格式不正确")

        agent = Agent(
            task="打开网址：https://test-xxxab.com/all/product/dashboard，点击'ROI报表'侧边菜单，之后点击'归因安装视角'按钮，进入归因安装视角页面",
            llm=llm,
            page=page,
        )
        await agent.run()
        input('Press Enter to close the browser...')


if __name__ == "__main__":
    asyncio.run(main())
