# 金融资产问答系统

> 基于大模型的全栈金融资产问答系统，集成**实时行情查询**、**历史走势分析**、**市场原因分析**与**金融知识 RAG 检索**四大能力，以"数据驱动 + LLM 语言组织"为核心设计原则，严格避免 LLM 产生幻觉数据。

---

## 1. 项目简介

本项目是一个面向个人投资者和金融学习者的智能问答系统，用户可以用自然语言提问，系统自动识别问题意图，从真实数据源获取行情或知识库，再由大语言模型组织成结构化、可读性强的中文回答。

**核心设计理念：**
- **数据与语言分离**：所有价格、涨跌幅数据由后端从 Yahoo Finance 实时获取并注入 Prompt，LLM 不允许自行生成任何数字；
- **意图驱动路由**：基于关键词匹配的多级路由器，将问题精准分发到行情 API 或 RAG 知识库；
- **防幻觉设计**：分析类问题要求 LLM 明确区分"客观数据"与"推断性分析"，并禁止编造新闻事件。

**主要功能：**

| 功能 | 示例问题 |
|------|---------|
| 实时股价查询 | "阿里巴巴当前股价是多少？" |
| 历史走势分析 | "BABA 最近 7 天涨跌情况如何？" |
| 市场异动分析 | "特斯拉最近为什么大跌？" |
| 金融知识问答 | "什么是市盈率？ROE 是什么意思？" |

---

## 2. 系统架构

### 2.1 整体架构图

```mermaid
graph TD
    User["用户浏览器<br/>localhost:3000"] -->|"HTTP POST /api/ask"| Next["Next.js 15 前端<br/>（API Rewrite 代理）"]
    Next -->|"转发至 localhost:8000"| Router["Query Router<br/>意图识别 + 实体提取"]

    Router -->|"market_price"| MP["Market Price Handler"]
    Router -->|"market_history"| MH["Market History Handler"]
    Router -->|"market_analysis"| MA["Market Analysis Handler"]
    Router -->|"knowledge"| KB["Knowledge Handler"]

    MP --> YF["Yahoo Finance API<br/>yfinance >= 1.0"]
    MH --> YF
    MA --> YF

    KB --> RAG["RAG Service<br/>FAISS + sentence-transformers"]
    RAG --> KBFiles["知识库文件<br/>market_concepts.txt<br/>financial_ratios.txt<br/>income_statement.txt"]

    YF --> AB["Answer Builder<br/>Prompt 构建"]
    RAG --> AB

    AB --> LLM["LLM API<br/>OpenAI-compatible<br/>（OpenRouter / DeepSeek / 直连）"]
    LLM --> AB
    AB --> Next
    Next --> User
```

### 2.2 目录结构

```
金融资产问答系统/
├── backend/
│   ├── .env                    # 环境变量（本地配置，不提交）
│   ├── .env.example            # 环境变量模板
│   ├── requirements.txt        # Python 依赖
│   └── app/
│       ├── main.py             # FastAPI 入口，CORS，RAG 预热
│       ├── config.py           # pydantic-settings 配置管理
│       ├── knowledge_base/     # 纯文本知识库
│       │   ├── market_concepts.txt
│       │   ├── financial_ratios.txt
│       │   └── income_statement.txt
│       ├── routers/
│       │   └── qa.py           # /api/ask 端点，错误兜底
│       └── services/
│           ├── query_router.py # 意图识别 + 股票代码提取
│           ├── market_data.py  # yfinance 封装，价格/历史/涨跌计算
│           ├── rag.py          # FAISS 索引构建与检索
│           ├── answer_builder.py # 按类型构建 Prompt，调用 LLM
│           └── llm.py          # OpenAI SDK 封装，超时配置
├── frontend/
│   └── src/
│       ├── app/
│       │   ├── page.tsx
│       │   └── layout.tsx
│       ├── components/
│       │   ├── ChatInterface.tsx      # 主对话界面
│       │   ├── MessageBubble.tsx      # 消息气泡（Markdown 渲染）
│       │   ├── QueryTypeBadge.tsx     # 查询类型标签
│       │   ├── ContextChunks.tsx      # RAG 来源（可折叠）
│       │   └── SuggestedQuestions.tsx # 示例问题面板
│       └── lib/
│           └── api.ts                 # 后端请求封装，错误处理
├── start_backend.bat           # Windows 一键启动后端
└── start_frontend.bat          # Windows 一键启动前端
```

---

## 3. 技术选型说明

| 层次 | 技术 | 版本 | 选型理由 |
|------|------|------|----------|
| 前端框架 | Next.js | 15 | 内置 API Rewrite 代理解决跨域问题，App Router 支持 RSC |
| UI 样式 | Tailwind CSS | 3.4 | 原子化 CSS，快速构建响应式专业界面，自定义 brand 色系 |
| Markdown 渲染 | react-markdown + remark-gfm | 9 / 4 | LLM 输出含标题/表格/粗体，需富文本渲染 |
| 后端框架 | FastAPI | 0.115 | 原生异步、Pydantic 数据验证、自动生成 OpenAPI 文档 |
| 行情数据 | yfinance | ≥ 1.0 | 免费、覆盖美股/港股，无需申请 API Key |
| LLM 调用 | openai SDK | 1.58 | 标准 OpenAI 兼容接口，通过 `base_url` 支持任意国内外模型 |
| 文本向量化 | sentence-transformers | 3.3 | 本地运行无外部依赖，`all-MiniLM-L6-v2` 支持多语言检索 |
| 向量数据库 | FAISS（IndexFlatIP） | 1.9 | 本地轻量，内积相似度等价余弦相似度（向量已归一化），无需部署服务 |
| 配置管理 | pydantic-settings | 2.6 | 自动读取 `.env` 文件，类型安全，支持字段覆盖 |
| 知识库格式 | 纯文本 Markdown | — | 人工维护成本低，直接 glob 扫描，易于扩展 |

**关键版本说明：** yfinance 须 `>= 1.0`。0.2.x 版本与当前 Yahoo Finance API 不兼容，会导致所有行情请求挂起并使服务器无响应。

---

## 4. Prompt 设计思路

### 4.1 系统级约束（System Prompt）

所有问题类型共用一个系统提示，强制 LLM 遵守以下规则：

```
1. 数据优先：所有价格、涨跌数据必须来源于工具提供的真实数据，绝不编造。
2. 明确区分：清晰区分「客观数据」和「分析性描述」。
3. 结构化输出：回答要层次分明，使用标题或分段。
4. 不预测未来：不做价格预测或投资建议。
5. 承认不确定性：对于原因分析，明确说明是推测还是已证实事件。
6. 语言：用中文回答。
```

### 4.2 分类 Prompt 策略

不同意图的问题，Answer Builder 构建不同结构的 Prompt，将后端计算好的数据直接内联进去：

| 问题类型 | 注入数据 | Prompt 结构要求 |
|---------|---------|----------------|
| `market_price`（当前行情） | 实时价格、涨跌幅、市值、交易所、时间戳 | 第一段核心价格数据，第二段背景信息，注明数据来源 |
| `market_history`（历史走势） | 7日/30日起止价、涨跌幅、上涨/下跌天数 | 数据摘要 → 趋势描述 → 数据局限说明 |
| `market_analysis`（异动分析） | 30日最大单日波动 Top5、当前价格 | 客观数据 → 可能影响因素（明确标注为推断）→ 建议查阅新闻来源 |
| `knowledge`（金融知识） | RAG 检索片段（最多 4 段，带来源文件名） | 直接回答 → 详细解释 → 标注知识来源（知识库/通用知识） |

### 4.3 防幻觉关键设计

- **原因分析禁止捏造**：Prompt 明确注明「不要编造具体新闻事件或日期，除非你确实知道」，并建议用户通过 Bloomberg/Reuters 查阅。
- **数字由后端注入**：所有价格、涨跌幅、天数均由 `market_data.py` 计算后以字符串注入，LLM 只负责语言组织，不允许生成新的数字。
- **RAG 来源标注**：知识问答 Prompt 要求 LLM 区分哪些内容来自知识库，哪些是通用金融知识补充。

---

## 5. 数据来源说明

### 5.1 行情数据

| 数据类型 | 来源 | 延迟 | 覆盖范围 |
|---------|------|------|---------|
| 实时股价 | Yahoo Finance（yfinance `fast_info`） | 15-20 分钟 | 美股、港股、ETF |
| 历史 OHLCV | Yahoo Finance（yfinance `history()`） | T+0 | 可查询任意区间 |
| 涨跌幅、趋势分类 | 后端 Python 计算 | — | 基于历史数据衍生 |

数据获取策略采用双路 fallback：
1. **Primary**：`fast_info`（单次轻量请求，获取实时价格）
2. **Fallback**：`history("5d")`（从近 5 日收盘价中取最新值）

遇到 Yahoo Finance 限流（HTTP 429）时，系统会捕获并向用户返回友好提示，建议等待 1-2 分钟后重试。

### 5.2 金融知识库

知识库由手工编写，以 Markdown 格式存储于 `backend/app/knowledge_base/`，当前包含三个文件：

| 文件 | 内容 |
|------|------|
| `market_concepts.txt` | 牛市/熊市、波动率、VIX、市场情绪等基础市场概念 |
| `financial_ratios.txt` | 市盈率（P/E）、市净率（P/B）、ROE、ROA、EPS 等估值指标 |
| `income_statement.txt` | 收入、净利润、EBITDA、自由现金流等财务报表概念 |

知识库在 RAG 服务启动时被切分（按词粒度分块，chunk_size=400，overlap=80）、向量化并构建 FAISS 索引，索引结果缓存至 `backend/app/.rag_cache/`，重启后直接复用。

### 5.3 分析推断部分

对于"为什么大涨/大跌"类问题，系统仅提供**框架性分析**（宏观经济、财报、政策、情绪等因素类别），明确标注为推断，不来自任何实时新闻 API。用户需自行通过 Bloomberg、Reuters 等渠道核实具体事件。

---

## 6. 本地运行方法

### 前置条件

- Python **3.10+**
- Node.js **18+**
- 网络可访问 Yahoo Finance 和所选 LLM API 端点

### 方法一：Windows 一键启动（推荐）

**Step 1** — 配置 LLM API Key

编辑 `backend/.env`，填入你的 API Key（默认走 OpenRouter）：

```env
OPENAI_API_KEY=sk-or-v1-你的Key
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_MODEL=openai/gpt-4o-mini
```

> 申请 OpenRouter Key：https://openrouter.ai/keys（免费注册，充值即用）

**Step 2** — 启动后端

双击 `start_backend.bat`，等待窗口出现：
```
Application startup complete.
Uvicorn running on http://127.0.0.1:8000
```
> 首次启动会自动创建虚拟环境、安装依赖、下载 embedding 模型（约 90MB），需要几分钟。

**Step 3** — 启动前端

双击 `start_frontend.bat`，等待窗口出现：
```
Ready in ...ms
```

**Step 4** — 打开浏览器访问 `http://localhost:3000`

### 方法二：手动启动（macOS / Linux / 自定义）

```bash
# ── 后端 ──
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # 编辑 .env 填入 API Key
uvicorn app.main:app --reload --port 8000

# ── 前端（新终端）──
cd frontend
npm install
npm run dev
```

### LLM 配置选项

系统支持任何 OpenAI 兼容端点，修改 `backend/.env` 的三行即可切换：

| Provider | `OPENAI_BASE_URL` | 推荐模型 ID |
|----------|-------------------|------------|
| OpenRouter（默认） | `https://openrouter.ai/api/v1` | `openai/gpt-4o-mini` |
| OpenAI 直连 | `https://api.openai.com/v1` | `gpt-4o-mini` |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| Moonshot | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` |

> **速度建议**：推理型模型（如 Qwen3、o1 系列）响应较慢（30-120 秒），建议使用 `gpt-4o-mini` 或 `deepseek-chat` 以获得 5-15 秒的响应体验。

### API 文档

后端启动后访问 `http://localhost:8000/docs` 查看自动生成的 Swagger UI。

---

## 7. 核心功能说明

### 7.1 Query Router — 意图识别与路由

`query_router.py` 是系统的核心分发器，基于关键词匹配实现轻量级意图识别，无需调用 LLM 即可完成路由，延迟 < 1ms。

**路由流程：**

```
用户问题
   │
   ├─ Step 1: 已知资产名称匹配（最长优先）
   │   检索 KNOWN_ASSETS 列表（含中英文、别名）
   │   例：「阿里巴巴」「alibaba」「BABA」均映射到同一资产
   │
   ├─ Step 2: 大写 Ticker 正则匹配（仅限 Step 1 未命中）
   │   匹配 \b[A-Z]{2,5}\b，但检测到金融知识关键词时降级为 KNOWLEDGE
   │   例：「PE ratio explained」中的 PE 不当作股票代码
   │
   ├─ Step 3: 意图关键词分类
   │   • HISTORY_KEYWORDS：「7天」「走势」「近期」「trend」…
   │   • ANALYSIS_KEYWORDS：「为什么」「原因」「why」…
   │   • KNOWLEDGE_KEYWORDS：「市盈率」「ROE」「what is」…
   │   • PRICE_KEYWORDS：「股价」「current」「今日」…
   │
   └─ Step 4: 路由决策
       ├─ 已知资产 + 分析关键词 → MARKET_ANALYSIS
       ├─ 已知资产 + 历史关键词 → MARKET_HISTORY
       ├─ 已知资产（默认）     → MARKET_PRICE
       ├─ 仅知识关键词          → KNOWLEDGE
       └─ 其余                  → UNKNOWN（兜底 LLM 判断）
```

提取到资产名称后，通过 `resolve_ticker()` 统一映射到标准 Ticker（如 `"阿里巴巴"` → `"BABA"`，`"腾讯"` → `"0700.HK"`）。

### 7.2 Market Data Service — 行情数据

`market_data.py` 封装了所有 Yahoo Finance 数据获取逻辑，对上层透明地处理限流、空数据和网络异常。

**实时价格获取**（`get_current_price`）：

```
fast_info（轻量）
   ├─ 成功 → 返回价格、涨跌幅、市值、交易所
   └─ 失败 → history("5d") 取最后一根收盘价
              ├─ 成功 → 返回基础价格数据
              └─ 失败 → 返回结构化错误 dict（error_code + error_message）
```

**历史数据获取**（`get_historical_prices` / `get_7d_and_30d_performance`）：

- 后端计算涨跌幅、上涨天数、下跌天数、趋势分类（明显上涨/小幅上涨/横盘震荡/小幅下跌/明显下跌）
- 一次调用同时返回 7 日和 30 日指标，节省 API 请求次数

所有错误统一以 `{"error": error_code, "error_message": ...}` 格式返回，由 `qa.py` 路由器检测后转换为中文提示，不暴露底层异常堆栈。

### 7.3 RAG 知识问答

`rag.py` 实现了完整的 Retrieval-Augmented Generation 流程：

**建索引阶段**（服务启动时执行）：
1. glob 扫描 `knowledge_base/*.txt` 和 `*.md`
2. 按空白符切词，滑动窗口分块（chunk_size=400 词，overlap=80 词）
3. 用 `all-MiniLM-L6-v2` 模型将所有 chunk 向量化（L2 归一化）
4. 构建 `faiss.IndexFlatIP`（内积 = 余弦相似度）
5. 序列化索引和 chunk 列表到 `.rag_cache/`，下次启动直接加载

**检索阶段**（用户提问时）：
1. 对用户问题向量化
2. FAISS 返回 Top-K 最相似 chunk（默认 K=4）
3. 将 chunk 文本和来源文件名格式化后注入 Prompt
4. 前端展示可折叠的"检索依据"面板，显示来源文件和相似度得分

**索引重建**（管理接口）：
```bash
POST http://localhost:8000/api/rag/rebuild
```
知识库文件更新后调用此接口可热重建索引，无需重启服务。

### 7.4 Answer Builder — Prompt 构建

`answer_builder.py` 是 LLM 的唯一入口，根据路由类型调用不同的 Prompt 模板：

- 所有数值（价格、涨跌幅、天数）均以字符串形式硬编码注入 Prompt，LLM 无法生成新数字
- 分析类问题明确指示 LLM：「首先陈述客观事实，然后说明可能影响因素，明确标注为推断」
- LLM 调用设置 120 秒超时，避免 reasoning 型模型长时间挂起导致服务无响应

---

## 8. 优化与扩展思考

### 8.1 已实施的工程优化

| 优化点 | 实现方式 |
|-------|---------|
| 防幻觉 | 数据由后端注入，LLM 不生成数字 |
| 限流处理 | 检测 HTTP 429，返回中文友好提示 |
| 中文路径兼容 | FAISS 索引用 Python I/O 序列化，绕过 C++ 层 Unicode 路径问题 |
| 启动缓存 | RAG 索引缓存到磁盘，重启无需重新向量化 |
| 错误兜底 | 所有异常均返回 HTTP 200 + 结构化错误，前端始终能渲染 |
| LLM 超时 | `timeout=120s`，防止 reasoning 模型挂死服务 |

### 8.2 数据层扩展

- **更高频数据**：接入 Alpha Vantage / Polygon.io 获取分钟级实时数据，支持盘中分析
- **A 股支持**：接入 AKShare 或 Tushare，补充沪深 300 等 A 股行情
- **新闻上下文**：接入 NewsAPI 或 RSS，为原因分析提供真实新闻事件，消除"推断"局限

### 8.3 RAG 层扩展

- **中文 Embedding 模型**：替换为 `text2vec-base-chinese` 或 `BAAI/bge-base-zh`，提升中文语义检索精度
- **财报 PDF 解析**：引入 PyMuPDF，将上市公司财报 PDF 解析为结构化文本后入库
- **混合检索**：BM25 稀疏检索 + 向量检索双路 → Reciprocal Rank Fusion 重排，提升召回率

### 8.4 LLM 层扩展

- **流式输出**：引入 Server-Sent Events（SSE），LLM 生成过程实时推流到前端，消除等待白屏
- **Function Calling**：将行情 API 和 RAG 检索封装为 Tool，让 LLM 自主决策调用顺序，支持更复杂的多步推理
- **多轮上下文**：在会话中维护历史消息，支持追问（"那它的 PE 是多少？"能关联上一轮的公司）

### 8.5 产品层扩展

- **走势图可视化**：集成 Recharts，将 30 日 OHLCV 数据渲染为 K 线图
- **自选股列表**：持久化用户常用股票，支持一键查询所有自选股快照
- **问答历史**：接入 SQLite 或 IndexedDB，持久化对话记录
- **部署上线**：后端容器化（Docker），前端部署 Vercel，接入真实域名和 HTTPS
