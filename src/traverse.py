from playwright.sync_api import Playwright, sync_playwright, BrowserContext, Browser
import os
import json
from tests.models.enums import TypeIndex

# 硬编码凭证（仅演示）
PAGE_TIMEOUT = 60000

HOST = "https://test2-xxxx.com"
DASHBOARD_PATH = "/xxxb/report/basic/xxaview?systemType=product&_r=1&productId=95be4417xxx&appId=&appIds="


def create_authenticated_context(p: Playwright) -> BrowserContext:
    """纯同步API实现（无异步调用）"""
    browser = p.chromium.launch(headless=False)  # 同步启动浏览器
    storage_state_path = "../data/login_state.json"
    if os.path.exists(storage_state_path) and os.path.getsize(storage_state_path) > 0:
        try:
            with open(storage_state_path, 'r') as f:
                storage_state = json.load(f)
            local_context = browser.new_context(storage_state=storage_state)  # 同步创建上下文
            # 监测session是否有效
            if not has_valid_session(local_context):
                local_context = perform_login(browser, p)  # 同步登录
        except json.JSONDecodeError:
            print(f"JSONDecodeError: 文件 {storage_state_path} 内容为空或格式不正确")
            local_context = perform_login(browser, p)  # 同步登录
    else:
        print(f"文件 {storage_state_path} 不存在或为空")
        local_context = perform_login(browser, p)  # 同步登录

    return local_context  # 上下文在with块外仍有效（Playwright特殊设计）


def perform_login(browser: Browser, p: Playwright) -> BrowserContext:
    """纯同步登录流程"""
    context = browser.new_context()  # 同步创建上下文
    page = context.new_page()  # 同步创建页面

    page.goto(HOST + "/login")  # 同步导航
    page.get_by_placeholder("邮箱").fill(USER_EMAIL)  # 同步填充
    page.get_by_placeholder("密码").fill(USER_PASSWORD)  # 同步填充
    # 选中多选框，在多个多选框中选中第二个
    page.get_by_role("checkbox").nth(1).check()  # 同步勾选

    with page.expect_navigation(wait_until="domcontentloaded", timeout=PAGE_TIMEOUT):  # 同步等待导航
        page.get_by_role("button", name="登录").click()  # 同步点击

    context.storage_state(path="../data/login_state.json")  # 同步保存会话
    page.close()  # 同步关闭页面
    return context


def has_valid_session(context: BrowserContext) -> bool:
    """纯同步会话验证"""
    page = context.new_page()
    try:
        page.goto(f"{HOST}/all/product/dashboard", timeout=0)  # 同步导航
        page.wait_for_load_state("domcontentloaded", timeout=0)
        # 验证用户名是否正确
        user_name_element = page.get_by_text(USER_NANE)
        return user_name_element.is_visible()  # 同步检查元素是否可见
    except TimeoutError:
        print(f"❌ 页面加载超时。检查网络状态和页面加载逻辑。")
        return False
    except Exception as e:
        print(f"❌ 主页用户校验失败: {e}")
        return False
    finally:
        page.close()


def traverse_authenticated_site(context: BrowserContext):
    """纯同步遍历与检查，实现对不同账号、不同权限，自动遍历其有权限的所有页面
    1. 根据页面结构从上到下遍历
    2. 先遍历全部应用、全部产品下的所有页面，包括资产管理
    3. 在全部应用、全部产品基础下加上产品区域——中国大陆、非中国大陆，再重新进行遍历（只需要覆盖左边菜单栏）
    4. 切换到单个产品下，重新遍历一次
    5. 切换到单个应用下，重新遍历一次"""
    start_url = f"{HOST}{DASHBOARD_PATH}"
    visited_urls = set()
    queue = [start_url]
    print(f"全部产品下的页面遍历")
    # 0: 全部产品下的页面遍历
    # 1: 全部应用下的页面遍历
    # 2: 全部产品+中国大陆下的页面遍历
    # 3: 全部产品+非中国大陆下的页面遍历
    # 4: 单个产品下的页面遍历
    # 5: 单个应用下的页面遍历
    type_index = 4
    template_clicked = False  # 标志变量，确保只点击一次
    asset_clicked = False
    account_clicked = False
    analysis_clicked = False
    data_manage_clicked = False
    while type_index < 5:
        while queue:
            current_url = queue.pop(0)
            if current_url in visited_urls:
                continue
            page = context.new_page()  # 同步创建页面
            try:
                page.goto(current_url, timeout=PAGE_TIMEOUT)  # 同步导航
                visited_urls.add(current_url)
                # 处理功能推荐弹窗
                btn_xpath = '//span[@class="btn done"]'
                btn_done = page.locator(btn_xpath)
                if btn_done.count() > 0 and btn_done.is_visible():
                    btn_done.click()
                check_health(page)  # 同步健康检查
                # 同步提取链接，示例：/all/product/report/optimize，然后拼接host组装成完整URL
                add_links(page, queue, visited_urls, type_index)
                if not template_clicked:
                    # 获取看板下的链接
                    template = page.get_by_text("看板").first
                    if template.count() > 0 and template.is_visible():
                        template.click()
                        template_clicked = True
                        add_links(page, queue, visited_urls, type_index)
                if not analysis_clicked:
                    # 获取分析下的链接
                    element = page.get_by_text("分析").first
                    if element.count() > 0 and element.is_visible():
                        element.hover()
                        analysis_clicked = True
                        add_links(page, queue, visited_urls, type_index)
                if not data_manage_clicked:
                    # 获取分析下的链接
                    element = page.get_by_text("数据管理").first
                    if element.count() > 0 and element.is_visible():
                        element.hover()
                        data_manage_clicked = True
                        add_links(page, queue, visited_urls, type_index)
                if not asset_clicked and type_index in [0, 1]:
                    # 获取资产管理下的链接
                    xpath = '//span[@class="anticon se-my-icon asset-manage"]'
                    element = page.locator(xpath)
                    if element.count() > 0 and element.is_visible():
                        element.click()
                        asset_clicked = True
                        add_links(page, queue, visited_urls, type_index)
                if not account_clicked:
                    xpath = '//span[@class="role ant-dropdown-trigger"]'
                    element = page.locator(xpath)
                    if element.count() > 0 and element.is_visible():
                        element.hover()
                        with context.expect_page() as new_page_info:
                            page.get_by_text("账户管理").click()
                        # 进入账号管理页面
                        new_page = new_page_info.value
                        new_page.wait_for_load_state("domcontentloaded", timeout=PAGE_TIMEOUT)
                        account_clicked = True
                        add_links(new_page, queue, visited_urls, type_index)
                        new_page.close()
            except Exception as e:
                print(f"❌ 页面 {current_url} 处理失败: {e}")
            finally:
                page.close()  # 同步关闭页面
        type_index = type_index + 1


def add_links(page, queue, visited_urls, type_index, product_key):
    # 定义 URL 参数映射
    url_params = {
        TypeIndex.ALL_PRODUCTS: "",
        TypeIndex.ALL_APPS: "",
        TypeIndex.SINGLE_PRODUCT: f"systemType=product&productId={product_key}"
    }
    links = page.get_by_role("link").all()  # 获取所有链接
    for link in links:
        href = link.get_attribute("href")  # 同步获取属性
        if href:
            # 如果是单个产品、单个应用、指定了区域，则需要拼接url，加上指定参数
            # 拼接完整URL
            if href.startswith("/"):
                base_url = f"{HOST}{href}"
                params = url_params.get(type_index, "")
                full_url = f"{base_url}{params}"
            else:
                full_url = href
            # 避免重复添加，去重逻辑
            if (full_url not in visited_urls) and (full_url not in queue):
                queue.append(full_url)


def check_health(page):
    """纯同步健康检查"""
    print(f"check_health url: {page.url}")
    check_console_errors(page)
    check_error_dialog(page)


def check_console_errors(page):
    """同步捕获控制台错误"""
    errors = []
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.wait_for_load_state("networkidle", timeout=PAGE_TIMEOUT)  # 同步等待加载完成
    if errors:
        print(f"\n🚨 控制台错误（{page.url}）:")
        for err in errors:
            print(f"  ⚠️ {err}")


def check_error_dialog(page):
    """同步渲染检查"""
    try:
        page.wait_for_load_state("networkidle", timeout=PAGE_TIMEOUT)  # 同步等待加载完成
        # 异常弹窗识别，如发现新类型弹窗，请添加识别逻辑
        xpath = '//div[@class="ant-message"]'
        error_dialog = page.locator(xpath)
        if error_dialog.count() > 0 and error_dialog.is_visible():
            print(f"\n📈 页面出现异常弹窗，需要关注（{page.url}）")
            # todo 添加识别弹窗内容和页面截图
    except:
        print(f"\n📉 异常弹窗识别失败（{page.url}）: 需要修改识别代码")


# 主程序（纯同步流程）
if __name__ == "__main__":
    # 注意：Playwright的sync_playwright()上下文管理器会自动管理资源
    with sync_playwright() as p:  # 同步上下文
        context = create_authenticated_context(p)  # 内部已处理同步逻辑
        print("\n开始检查网站（登录态）...")
        traverse_authenticated_site(context)
        # 上下文和浏览器在with块结束后自动关闭
    print("\n检查完成！结果已输出。")
