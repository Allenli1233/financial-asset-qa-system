"""
Answer builder: takes structured data from market_data / RAG
and calls the LLM to produce the final structured response.
"""
from app.services.llm import chat_completion
from app.services.market_data import get_current_price, get_7d_and_30d_performance, get_historical_prices
from app.services import rag

SYSTEM_PROMPT = """你是一位专业的金融分析助手。你的回答必须遵循以下原则：

1. **数据优先**：所有价格、涨跌数据必须来源于工具提供的真实数据，绝不编造。
2. **明确区分**：清晰区分「客观数据」和「分析性描述」。
3. **结构化输出**：回答要层次分明，使用标题或分段。
4. **不预测未来**：不做价格预测或投资建议。
5. **承认不确定性**：对于原因分析，明确说明是推测还是已证实事件。
6. **语言**：用中文回答。
"""


async def answer_market_price(question: str, ticker: str) -> dict:
    """Answer a current price question."""
    data = get_current_price(ticker)
    if not data.get("price"):
        return {
            "answer": f"抱歉，无法获取 **{ticker}** 的当前价格数据，请检查股票代码是否正确。",
            "data": data,
            "type": "market_price",
        }

    prompt = f"""用户问题：{question}

以下是从市场数据 API 获取的真实数据（请严格基于此作答，不要编造任何数字）：

股票代码：{data['ticker']}
公司名称：{data['name']}
当前价格：{data['price']} {data['currency']}
今日涨跌幅：{data.get('change_pct_today', 'N/A')}%
市值：{data.get('market_cap', 'N/A')}
交易所：{data.get('exchange', 'N/A')}
数据时间：{data['timestamp']} (UTC)

请给出一个简洁、专业的回答，格式如下：
- 第一段：核心数据（价格、涨跌）
- 第二段：简要背景（市值、交易所等）
- 注明数据来源为实时行情 API
"""
    answer = await chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return {"answer": answer, "data": data, "type": "market_price"}


async def answer_market_history(question: str, ticker: str) -> dict:
    """Answer a historical trend / performance question."""
    perf = get_7d_and_30d_performance(ticker)
    if "error" in perf:
        return {
            "answer": f"无法获取 **{ticker}** 的历史数据：{perf['error']}",
            "data": perf,
            "type": "market_history",
        }

    d7 = perf.get("7d", {})
    d30 = perf.get("30d", {})

    prompt = f"""用户问题：{question}

以下是从市场数据 API 获取的真实历史数据：

股票代码：{ticker}

**近 7 日**（{d7.get('start_date')} → {d7.get('end_date')}）：
- 起始价：{d7.get('start_price')} | 最新价：{d7.get('end_price')}
- 区间涨跌幅：{d7.get('change_pct')}%
- 上涨天数：{d7.get('up_days')} | 下跌天数：{d7.get('down_days')}

**近 30 日**（{d30.get('start_date')} → {d30.get('end_date')}）：
- 起始价：{d30.get('start_price')} | 最新价：{d30.get('end_price')}
- 区间涨跌幅：{d30.get('change_pct')}%
- 上涨天数：{d30.get('up_days')} | 下跌天数：{d30.get('down_days')}

请按以下结构回答（严格基于上述数据）：
1. 📊 数据摘要（7日 / 30日涨跌幅）
2. 📈 趋势描述（上涨/下跌/震荡，结合天数分布）
3. ⚠️ 数据局限说明（如数据为历史价格，不代表未来走势）
"""
    answer = await chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return {"answer": answer, "data": perf, "type": "market_history"}


async def answer_market_analysis(question: str, ticker: str) -> dict:
    """Answer a 'why did X move' type question."""
    # Get 30-day data to provide factual context
    perf = get_7d_and_30d_performance(ticker)
    current = get_current_price(ticker)

    data = {"performance": perf, "current": current}
    if "error" in perf:
        hist_context = "（无法获取历史数据）"
    else:
        d30 = perf.get("30d", {})
        records = perf.get("records_30d", [])
        # Find the biggest movers
        daily_moves = []
        for i in range(1, len(records)):
            prev_c = records[i - 1]["close"]
            curr_c = records[i]["close"]
            if prev_c:
                pct = round((curr_c - prev_c) / prev_c * 100, 2)
                daily_moves.append((records[i]["date"], pct, curr_c))
        daily_moves.sort(key=lambda x: abs(x[1]), reverse=True)
        top_moves = daily_moves[:5]

        hist_context = f"""
近30日区间涨跌：{d30.get('change_pct')}%（{d30.get('start_date')} → {d30.get('end_date')}）
近30日最大单日波动（按幅度排序）：
""" + "\n".join(f"  • {d}: {p:+.2f}% → 收盘 {c}" for d, p, c in top_moves)

    prompt = f"""用户问题：{question}

以下是真实市场数据（来自 Yahoo Finance API）：

股票代码：{ticker}
公司：{current.get('name', ticker)}
当前价格：{current.get('price')} {current.get('currency', 'USD')}

{hist_context}

**重要指引（请严格遵守）**：
1. 首先陈述上述客观数据中的价格变化事实
2. 然后说明「可能的影响因素」，并明确标注这是推断，不是确认事实
3. 常见影响股价的因素类别包括：财报、宏观经济数据、行业政策、管理层变动、市场情绪等
4. **不要编造具体新闻事件或日期**，除非你确实知道
5. 建议用户通过 Bloomberg、Reuters 等渠道查阅具体新闻
6. 不预测未来走势

请按以下结构回答：
### 📊 客观数据
（基于上方真实数据，描述价格走势）

### 🔍 可能的影响因素（推断性分析）
（列举可能影响该股的常见因素类别，明确说明是分析框架而非确认原因）

### ⚠️ 重要说明
（说明数据局限和不确定性，建议用户自行查阅新闻来源）
"""
    answer = await chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return {"answer": answer, "data": data, "type": "market_analysis"}


async def answer_knowledge(question: str) -> dict:
    """Answer a conceptual/knowledge question via RAG."""
    chunks = rag.retrieve(question, top_k=4)
    context = rag.format_context(chunks)

    if not chunks:
        context_note = "（知识库中未找到相关内容，以下回答基于通用金融知识）"
    else:
        context_note = f"（已从知识库检索到 {len(chunks)} 个相关片段）"

    prompt = f"""用户问题：{question}

{context_note}

检索到的知识库内容：
{context if context else "（无检索结果）"}

请基于以上检索内容回答用户问题。如果检索内容不足，可以补充通用金融知识，但请明确说明哪部分来自知识库，哪部分是通用知识。

回答格式：
1. 直接回答问题
2. 如有必要，给出详细解释
3. 注明知识来源（知识库 / 通用金融知识）
"""
    answer = await chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    sources = list({c["source"] for c in chunks}) if chunks else []
    return {
        "answer": answer,
        "data": {"retrieved_chunks": len(chunks), "sources": sources},
        "type": "knowledge",
        "context_chunks": [{"text": c["text"][:200], "source": c["source"], "score": c.get("score")} for c in chunks],
    }


async def answer_unknown(question: str) -> dict:
    """Fallback for unclassified questions."""
    prompt = f"""用户提问：{question}

请判断这是否是一个金融相关问题，并尽力回答。如果不是金融问题，请礼貌地说明本系统专注于金融资产问答。"""
    answer = await chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return {"answer": answer, "data": {}, "type": "unknown"}
