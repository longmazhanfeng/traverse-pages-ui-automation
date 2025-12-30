
# 🧪 traverse-pages-ui-automation(自动化前端页面遍历测试工具)

本项目基于 **Playwright + pytest + Allure** 构建了一个自动化 E2E 测试脚本，用于模拟用户在 Web 应用中进行页面导航、点击操作，并检测页面异常弹窗、控制台错误、API 响应状态码等信息。所有错误将被统一收集并附加截图至 Allure 报告。

---

## ✅ 功能亮点

- 🔁 支持多账号、多权限（场景）组合参数化测试  
- 📸 出现错误时自动截图，并附加到 Allure 报告  
- 📊 收集多个错误并统一断言，避免单个错误中断整个流程  
- 📑 自动生成 Allure 报告，展示失败截图和详细日志  
- 🌑 通过 `.env` 文件支持无头模式运行（HEADLESS=True）  

---

## 📦 项目结构概览

```bash
seFeAiTraversePages/
├── .env                          # 环境变量配置
├── requirements.txt              # Python 依赖列表
├── README.md                     # 当前文档
├── Jenkinsfile                   # Jenkins CI/CD 配置
├── data/
│   ├── login_state.json          # 登录状态缓存文件
│   └── traverse_condition_pro.json # 测试数据配置
├── screenshots/                  # 截图输出目录（自动生成）
├── allure-results/               # Allure 原始结果目录
├── allure-report/                # Allure HTML 报告生成目录
└── tests/
    ├── test_portal_fe.py         # 主测试逻辑
    ├── conftest.py               # pytest 钩子与 fixture 配置
    └── models/
        ├── error_collector.py    # 错误收集器 + 截图逻辑
        ├── site_account.py       # 账号模型定义
        └── enums.py              # 页面类型枚举
```


---

## 🧭 核心功能说明

### 1. **多账号+多场景参数化测试**

通过读取 JSON 测试数据文件：

```json
{
  "host": "https://www.xxxtest.com",
  "accounts": [
    {
      "email": "test@example.com",
      "password": "******",
      "user_name": "张三",
      "product_key": "1001",
      "app_id": "2001",
      "region": "all"
    }
  ]
}
```


构造 `(account, type_index)` 组合参数，实现对每个账号在不同场景下的完整页面路径遍历。

---

### 2. **页面遍历逻辑**

支持以下页面类型（由 `TypeIndex` 定义）：

| 类型 | 描述 |
|------|------|
| ALL_PRODUCTS | 所有产品页 |
| ALL_APPS | 所有应用页 |
| SINGLE_PRODUCT | 单个产品页 |
| SINGLE_APP | 单个应用页 |

遍历方式：
- 从起始 URL 开始，提取所有 `<a>` 标签链接；
- 拼接 URL 参数（如 `systemType=product`）；
- 使用 BFS 算法递归访问所有可点击页面；

---

### 3. **错误收集机制**

使用 [ErrorCollector](tests/models/error_collector.py) 类统一管理错误信息：

```python
from tests.models.error_collector import ErrorCollector

def check_error_dialog(page, load_state, error_collector):
    ...
    if error_dialog.is_visible():
        error_collector.add_error("出现错误弹窗", page)
```


#### 特点：

- 支持添加截图路径到错误信息中；
- 不中断测试流程，继续执行后续页面检查；
- 最终统一抛出所有错误（[assert_all()](tests/models/error_collector.py#L36-L39)）；

---

### 4. **自动截图机制**

- 每次发现错误时调用 [take_screenshot(page)](tests/models/error_collector.py#L7-L12)
- 截图保存路径为：`screenshots/error_时间戳.png`
- 截图自动附加到 Allure 报告中（使用 `allure.attach.file()`）

---

### 5. **Allure 报告集成**

- 所有错误及截图会自动附加到 Allure 报告；
- 支持 feature/story 分类；
- 可在 Jenkins 中直接查看报告详情；
- 运行命令示例：

```bash
pytest tests/test_portal_fe.py --alluredir=./allure-results
allure serve ./allure-results
```


> ✅ 已完全移除 `pytest-html`，仅保留 Allure 报告支持。

---

## ⚙️ 环境配置

### `.env` 文件说明

```env
# 是否启用浏览器无头模式
HEADLESS=True
```


> ✅ 使用 `python-dotenv` 加载环境变量，在 [conftest.py](tests/conftest.py) 中读取。

---

## 📦 依赖管理

使用 [requirements.txt](requirements.txt) 管理依赖，推荐使用虚拟环境安装：

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```


---

## 🛠️ Jenkins CI/CD 集成

提供完整的 [Jenkinsfile](Jenkinsfile)，支持：

- 指定 Python 版本（使用 pyenv）
- 安装系统依赖与字体支持
- 缓存 venv 和 playwright 浏览器
- 生成 Allure 结果并发布报告
- 归档截图和报告资源

---

## 📈 运行方式

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```


### 2. 配置测试数据

编辑 `data/traverse_condition_pro.json`，配置登录账号、权限、产品 ID 等信息。

### 3. 运行测试（Allure 报告）

```bash
cd tests/
pytest test_portal_fe.py --alluredir ../allure-results
```


### 4. 查看报告

```bash
allure serve ../allure-results
```


或生成静态 HTML 报告（需额外安装 allure-commandline）：

```bash
allure generate ../allure-results -o ../allure-report --clean
```


---

## 📝 示例日志输出

```text
❌ 页面 https://www.xxxtest.com/all/product/dataStatistics?id=-1&systemType=product&_r=1&appIds=
出现 No Permission 弹窗
截图路径：../screenshots/error_1718213678.png

⚠️ 页面 https://www.xxxtest.com/all/product/dashboard 出现控制台错误：ReferenceError: someFunction is not defined
截图路径：../screenshots/error_1718213679.png
```


---

## 📎 Allure 报告示例截图

| 列名 | 内容 |
|------|------|
| Feature | 页面遍历测试 |
| Story  | 单产品视角 |
| Step   | 页面加载检查、API 请求验证、弹窗识别等 |
| Attachment | 每个错误对应的截图（PNG） |
| Parameters | account, type_index 等测试参数 |

---

## 🛠 已解决的问题

| 问题 | 解决方式 |
|------|----------|
| 多个错误只记录最后一次截图 | 改为记录每个错误及对应的截图路径 |
| 日志信息不全 | 在错误信息中拼接截图路径 |
| assert False 中断测试 | 替换为软断言机制（收集后统一抛出） |
| pytest-html 报告冗余 | 移除 pytest-html，改用 allure-pytest |

---

## 📌 后续建议优化方向

| 功能 | 说明 |
|------|------|
| 更细粒度的错误分类 | 如弹窗、网络请求、JS 错误分开处理 |
| Allure 步骤注解 | 使用 `@allure.step()` 提升报告可读性 |
| 截图命名策略 | 可以根据 URL 或错误类型定制名称 |
| 邮件通知机制 | 失败时发送邮件并附上报告链接 |
| 失败重试机制 | 对部分失败页面增加重试逻辑 |

---

## 📚 总结

该项目实现了对 Web 页面的自动化深度遍历 + 错误收集 + 截图记录 + Allure 报告可视化，适用于：

- 👨‍💻 QA 团队进行回归测试  
- 🧪 自动化 UI 健康检查  
- 📈 页面渲染质量监控  

---

