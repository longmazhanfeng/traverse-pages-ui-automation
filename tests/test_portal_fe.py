import allure
import pytest
import logging
from playwright.sync_api import Playwright, sync_playwright, BrowserContext, Browser
import os
import json
from pathlib import Path

from tests.models.enums import TypeIndex
from tests.models.site_account import TestData
from tests.models.site_account import Account
from tests.models.error_collector import ErrorCollector

# 页面加载超时时间
PAGE_TIMEOUT = 60000
# 获取当前文件所在目录（test_portal_fe.py 所在目录）
ROOT_DIR = Path(__file__).parent.parent.resolve()
# 构建绝对路径
STORAGE_STATE_PATH = str(ROOT_DIR / "data" / "login_state.json")
TEST_DATA_PATH = str(ROOT_DIR / "data" / "traverse_condition_pro.json")
# TEST_DATA_PATH = "../data/traverse_condition_test.json"
# 后端接口白名单
WHITE_PATHS = ['/portal-api']

test_data = TestData.from_json(TEST_DATA_PATH)

# 参数化测试参数
# 构造参数：(account, type_index)
test_params = [
    (account, type_index)
    for account in test_data.accounts
    for type_index in TypeIndex
]


@pytest.fixture(scope="module")
def visited_pages():
    return {"asset": set(), "account": set()}


@allure.feature("页面遍历测试")
@pytest.mark.parametrize("account,type_index", test_params)
def test_traverse_page(account, type_index, visited_pages, request, env_vars):
    # 注意：Playwright的sync_playwright()上下文管理器会自动管理资源
    with sync_playwright() as p:  # 同步上下文
        context = create_authenticated_context(p, account, test_data.host, env_vars)  # 内部已处理同步逻辑
        logging.info(f"使用账号（{account.email}）进行页面遍历测试...")
        error_collector = ErrorCollector()
        request.node.error_collector = error_collector  # 绑定到 request.node
        traverse_authenticated_site(context, account, type_index, visited_pages, error_collector, request)
        # 上下文和浏览器在with块结束后自动关闭
    logging.info(f"账号（{account.email}）进行页面遍历测试完成！结果已输出。")


def create_authenticated_context(p: Playwright, account: Account, host: str, env_vars: dict) -> BrowserContext:
    """纯同步API实现（无异步调用）"""
    browser = p.chromium.launch(
        headless=env_vars["HEADLESS"],
        args=["--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage"]
    )
    if os.path.exists(STORAGE_STATE_PATH) and os.path.getsize(STORAGE_STATE_PATH) > 0:
        try:
            with open(STORAGE_STATE_PATH, 'r') as f:
                storage_state = json.load(f)
            local_context = browser.new_context(storage_state=storage_state)  # 同步创建上下文
            # 监测session是否有效
            if not has_valid_session(local_context, account, host):
                local_context = perform_login(browser, account, host)  # 同步登录
        except json.JSONDecodeError:
            logging.info(f"JSONDecodeError: 文件 {STORAGE_STATE_PATH} 内容为空或格式不正确")
            local_context = perform_login(browser, account, host)  # 同步登录
    else:
        logging.info(f"文件 {STORAGE_STATE_PATH} 内容为空或格式不正确")
        local_context = perform_login(browser, account, host)  # 同步登录

    return local_context  # 上下文在with块外仍有效（Playwright特殊设计）


def perform_login(browser: Browser, account: Account, host: str) -> BrowserContext:
    """纯同步登录流程"""
    context = browser.new_context()  # 同步创建上下文
    page = context.new_page()  # 同步创建页面

    page.goto(f"{host}/login")  # 同步导航
    page.get_by_placeholder("邮箱").fill(account.email)  # 同步填充
    page.get_by_placeholder("密码").fill(account.password)  # 同步填充
    # 选中多选框，存在多个多选框，选中第二个
    page.get_by_role("checkbox").nth(1).check()  # 同步勾选
    with page.expect_navigation(wait_until="domcontentloaded", timeout=PAGE_TIMEOUT):  # 同步等待导航
        page.get_by_role("button", name="登录").click()  # 同步点击
    context.storage_state(path=STORAGE_STATE_PATH)  # 同步保存会话
    page.close()  # 同步关闭页面
    return context


def has_valid_session(context: BrowserContext, account: Account, host: str) -> bool:
    """纯同步会话验证"""
    page = context.new_page()
    try:
        page.goto(f"{host}/all/product/dashboard", timeout=0)  # 同步导航
        page.wait_for_load_state("domcontentloaded", timeout=0)
        # 验证用户名是否正确
        user_name_element = page.get_by_text(account.user_name)
        return user_name_element.is_visible()  # 同步检查元素是否可见
    except TimeoutError:
        logging.info(f"❌ 页面加载超时。检查网络状态和页面加载逻辑。")
        return False
    except Exception as e:
        logging.info(f"❌ 主页用户校验失败: {e}")
        return False
    finally:
        page.close()


def traverse_authenticated_site(context: BrowserContext, account: Account, type_index: TypeIndex, visited_pages: dict, error_collector: ErrorCollector, request: pytest.FixtureRequest):
    """纯同步遍历与检查，实现对不同账号、不同权限，自动遍历其有权限的所有页面
    1. 根据页面结构从上到下遍历
    2. 先遍历全部应用、全部产品下的所有页面，包括资产管理
    3. 在全部应用、全部产品基础下加上产品区域——中国大陆、非中国大陆，再重新进行遍历（只需要覆盖左边菜单栏）
    4. 切换到单个产品下，重新遍历一次
    5. 切换到单个应用下，重新遍历一次"""
    # 定义 URL 参数映
    url_params = {
        TypeIndex.ALL_PRODUCTS: f"systemType=product",
        TypeIndex.ALL_APPS: f"systemType=app",
        TypeIndex.SINGLE_PRODUCT: f"systemType=product&productId={account.product_key}",
        TypeIndex.SINGLE_APP: f"systemType=app&productId={account.product_key}&appId={account.app_id}"
    }
    logging.info(f"遍历测试场景（{type_index.name}）...")
    if type_index == TypeIndex.SINGLE_PRODUCT or type_index == TypeIndex.SINGLE_APP:
        start_url = f"{test_data.host}{test_data.single_product_dashboard_path}?{url_params.get(type_index)}"
    else:
        start_url = f"{test_data.host}{test_data.all_product_dashboard_path}?{url_params.get(type_index)}"
    visited_urls = set()
    queue = [(start_url, "概览页")]
    template_clicked = False  # 标志变量，确保只点击一次
    analysis_clicked = False
    data_manage_clicked = False
    while queue:
        current_item = queue.pop(0)
        if isinstance(current_item, tuple):
            current_url, source_text = current_item
        else:
            current_url = current_item
            source_text = None
        if current_url in visited_urls:
            continue
        page = context.new_page()  # 同步创建页面
        try:
            page.goto(current_url, timeout=PAGE_TIMEOUT)
            # 初次校验页面加载情况
            check_health(page, "domcontentloaded", error_collector, current_url, source_text)
            visited_urls.add(current_url)
            # 处理功能推荐弹窗
            btn_xpath = '//span[@class="btn done"]'
            btn_done = page.locator(btn_xpath)
            if btn_done.count() > 0 and btn_done.is_visible():
                btn_done.click()

            # 等待页面数据加载完成后，再校验一次
            check_health(page, "networkidle", error_collector, current_url, source_text)
            # 同步提取链接，示例：/all/product/report/optimize，然后拼接host组装成完整URL
            add_links(page, queue, visited_urls, type_index, url_params, test_data.host)
            if not template_clicked:
                # 获取看板下的链接
                template = page.get_by_text("看板").first
                if template.count() > 0 and template.is_visible():
                    template.click()
                    template_clicked = True
                    add_links(page, queue, visited_urls, type_index, url_params, test_data.host)
            if not analysis_clicked:
                # 获取分析下的链接
                element = page.get_by_text("分析").first
                if element.count() > 0 and element.is_visible():
                    element.hover()
                    analysis_clicked = True
                    add_links(page, queue, visited_urls, type_index, url_params, test_data.host)
            if not data_manage_clicked:
                # 获取分析下的链接
                element = page.get_by_text("数据管理").first
                if element.count() > 0 and element.is_visible():
                    element.hover()
                    data_manage_clicked = True
                    add_links(page, queue, visited_urls, type_index, url_params, test_data.host)
            # 资产管理和账号管理页每个账号只用访问一次即可
            if account.email not in visited_pages["asset"] and type_index in [0, 1]:
                # 获取资产管理下的链接
                xpath = '//span[@class="anticon se-my-icon asset-manage"]'
                element = page.locator(xpath)
                if element.count() > 0 and element.is_visible():
                    element.click()
                    visited_pages["asset"].add(account.email)
                    add_links(page, queue, visited_urls, type_index, url_params, test_data.host)
            if account.email not in visited_pages["account"]:
                xpath = '//span[@class="role ant-dropdown-trigger"]'
                element = page.locator(xpath)
                if element.count() > 0 and element.is_visible():
                    element.hover()
                    with context.expect_page() as new_page_info:
                        page.get_by_text("账户管理").click()
                    # 进入账号管理页面
                    new_page = new_page_info.value
                    new_page.wait_for_load_state("domcontentloaded", timeout=PAGE_TIMEOUT)
                    visited_pages["account"].add(account.email)
                    add_links(new_page, queue, visited_urls, type_index, url_params, test_data.host)
                    new_page.close()
        except Exception as e:
            logging.info(f"❌ 页面 {current_url} 处理失败: {e}")
            # 触发页面截图
            error_collector.add_error(f"页面{current_url}处理失败", page)
        finally:
            page.close()  # 同步关闭页面
    # 测试结束前统一抛出错误
    error_collector.assert_all(request)


def add_links(page, queue, visited_urls, type_index, url_params, host):
    links = page.get_by_role("link").all()  # 获取所有链接
    for link in links:
        href = link.get_attribute("href")  # 同步获取属性
        text = link.inner_text().strip()
        if href:
            # 如果包含 "/dashboard/index"，则跳过本次循环
            if "/dashboard/index" in href:
                continue
            # 如果是单个产品、单个应用，则需要拼接url，加上指定参数
            # 拼接完整URL
            if href.startswith("/"):
                base_url = f"{host}{href}"
                # 拼接参数，如果已带参数，则不拼接
                if "?" in href:
                    full_url = base_url
                else:
                    full_url = f"{base_url}?{url_params.get(type_index)}"
            else:
                full_url = href
            # 检查 full_url 是否已存在于 visited_urls 或 queue
            url_exists = (
                full_url in visited_urls or
                any(item[0] == full_url for item in queue if isinstance(item, tuple))
            )

            if not url_exists:
                queue.append((full_url, text))


def check_health(page, load_state, error_collector, current_url, link_text):
    logging.info(f"来源链接文本: {link_text} | check_health url: {current_url}")
    check_error_dialog(page, load_state, error_collector, link_text)
    check_console_errors(page, load_state, error_collector, link_text)
    check_api_responses(page, error_collector, link_text)


def check_console_errors(page, load_state, error_collector, link_text):
    errors = []
    page.on("console", lambda msg_content: errors.append(msg_content.text) if msg_content.type == "error" else None)
    page.wait_for_load_state(load_state, timeout=PAGE_TIMEOUT)
    for err in errors:
        msg = f"⚠️ 页面（来源链接文本: {link_text}） {page.url} 出现控制台错误：{err}"
        logging.info(msg)
        error_collector.add_error(msg, page)


def check_error_dialog(page, load_state, error_collector, link_text):
    page.wait_for_load_state(load_state, timeout=PAGE_TIMEOUT)
    # 异常弹窗识别
    xpath = '//div[@class="ant-message"]'
    error_dialog = page.locator(xpath)
    if error_dialog.count() > 0 and error_dialog.is_visible():
        msg = f"❌ 页面（来源链接文本: {link_text}） {page.url}出现错误弹窗：{error_dialog.inner_text()}"
        logging.info(msg)
        error_collector.add_error(msg, page)

    perm_dialog = page.get_by_text("No Permission").first
    if perm_dialog.count() > 0 and perm_dialog.is_visible():
        msg = f"❌ 页面（来源链接文本: {link_text}） {page.url} 出现 No Permission 弹窗"
        logging.info(msg)
        error_collector.add_error(msg, page)

    no_permission_dialog = page.get_by_text("没有权限").first
    if no_permission_dialog.count() > 0 and no_permission_dialog.is_visible():
        msg = f"❌ 页面（来源链接文本: {link_text}） {page.url} 出现 没有权限 弹窗"
        logging.info(msg)
        error_collector.add_error(msg, page)


def check_api_responses(page, error_collector, link_text):
    """
    监听页面上所有的 API 响应，仅对白名单中的接口进行检查。
    如果状态码非 200，则记录 URL、状态码以及响应体内容。
    """

    def handle_response(response):
        try:
            status = response.status
            url = response.url
            # logging.info(f"接口请求成功（来源链接文本: {link_text}）\nURL: {url}\n状态码: {status}")

            # 判断是否匹配白名单中的任意路径
            if any(white in url for white in WHITE_PATHS):
                if status != 200:
                    try:
                        body_str = response.json()
                    except Exception:
                        try:
                            body_str = response.text()
                        except Exception:
                            body_str = "<无法读取响应内容>"

                    # 格式化响应内容（限制长度）
                    if isinstance(body_str, dict) or isinstance(body_str, list):
                        body_str = json.dumps(body_str, ensure_ascii=False, indent=2)

                    msg = (
                        f"❌ 接口请求失败（来源链接文本: {link_text}）\n"
                        f"URL: {url}\n"
                        f"状态码: {status}\n"
                        f"响应内容:\n{str(body_str)[:500]}"
                    )
                    logging.info(msg)
                    error_collector.add_error(msg, page)

        except Exception as e:
            logging.info(f"⚠️ 接口状态检查异常: {e}")

    # 注册响应监听器
    page.on("response", handle_response)
