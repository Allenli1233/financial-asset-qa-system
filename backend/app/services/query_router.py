"""
Query router: determines whether a question is market-data-related or knowledge-based.
"""
import re
from enum import Enum


class QueryType(str, Enum):
    MARKET_PRICE = "market_price"        # Current price / today's change
    MARKET_HISTORY = "market_history"    # Historical trends, period performance
    MARKET_ANALYSIS = "market_analysis"  # Why did X move? event-driven analysis
    KNOWLEDGE = "knowledge"              # Conceptual / educational question
    UNKNOWN = "unknown"


# Keywords that indicate the user wants *historical* data or a trend view
HISTORY_KEYWORDS = [
    "7天", "7日", "30天", "30日", "近期", "最近", "本周", "本月",
    "走势", "趋势", "涨跌情况", "历史", "过去", "区间", "这周", "这个月",
    "last week", "last month", "past", "trend", "performance", "history",
]

# Keywords that indicate current / real-time price
PRICE_KEYWORDS = [
    "当前", "现在", "今天", "今日", "现价", "最新", "目前", "多少钱",
    "是多少", "股价", "价格", "行情", "报价",
    "current", "now", "today", "latest", "price", "quote",
]

ANALYSIS_KEYWORDS = [
    "为什么", "为何", "原因", "什么原因", "受到", "影响", "导致",
    "why", "reason", "cause", "because", "due to",
    "大涨", "大跌", "异动",
]

KNOWLEDGE_KEYWORDS = [
    "什么是", "是什么", "如何", "怎么", "解释", "定义", "概念",
    "what is", "how to", "explain", "define", "difference", "区别",
    "市盈率", "pe ratio", "eps", "净利润", "收入", "revenue", "earnings",
    "财报", "财务", "资产负债", "现金流", "估值", "财务指标",
    "roe", "roa", "ebitda", "自由现金流", "市净率",
]

# Asset names — MUST be sorted longest-first so "阿里巴巴" matches before "阿里"
KNOWN_ASSETS = sorted([
    "阿里巴巴", "阿里",
    "腾讯",
    "特斯拉",
    "苹果",
    "谷歌",
    "微软",
    "英伟达",
    "亚马逊",
    "比亚迪",
    "京东",
    "拼多多",
    "网易",
    "百度",
    "alibaba", "baba",
    "tencent",
    "tesla", "tsla",
    "apple", "aapl",
    "google", "googl", "alphabet",
    "microsoft", "msft",
    "nvidia", "nvda",
    "amazon", "amzn",
    "meta", "facebook",
    "byd",
    "jd",
    "pdd",
    "netease", "ntes",
    "baidu", "bidu",
    "0700", "1211",
], key=len, reverse=True)  # longest first → greedy match


def route_query(question: str) -> tuple[QueryType, str | None]:
    """
    Returns (QueryType, extracted_asset_name_or_None).
    The returned asset name is the raw string matched from the question,
    which will be resolved to a ticker by market_data.resolve_ticker().
    """
    q_lower = question.lower()

    # --- Step 1: detect asset name from known list (longest match wins) ---
    asset_hit = None
    asset_from_known = False
    for asset in KNOWN_ASSETS:
        if asset in q_lower:
            asset_hit = asset
            asset_from_known = True
            break

    # --- Step 2: detect explicit uppercase ticker (e.g. "BABA", "TSLA") ---
    if not asset_hit:
        ticker_pattern = re.search(r'\b([A-Z]{2,5}(?:\.[A-Z]{2})?)\b', question)
        if ticker_pattern:
            candidate = ticker_pattern.group(1)
            stop_words = {"I", "A", "AN", "THE", "IS", "IT", "IN", "ON", "AT", "BY", "OR"}
            if candidate not in stop_words:
                asset_hit = candidate

    # --- Step 3: classify keyword intent ---
    has_analysis_kw = any(kw in q_lower for kw in ANALYSIS_KEYWORDS)
    has_history_kw = any(kw in q_lower for kw in HISTORY_KEYWORDS)
    has_knowledge_kw = any(kw in q_lower for kw in KNOWLEDGE_KEYWORDS)

    # --- Step 4: routing decision ---
    if asset_hit:
        # Regex-matched tickers (PE, ROE, EPS, etc.) are often financial terms, not stock
        # symbols. If knowledge keywords are also present, prefer knowledge routing.
        if not asset_from_known and has_knowledge_kw:
            return QueryType.KNOWLEDGE, None
        if has_analysis_kw:
            return QueryType.MARKET_ANALYSIS, asset_hit
        if has_history_kw:
            return QueryType.MARKET_HISTORY, asset_hit
        # Default for any asset question without history/analysis cues → current price
        return QueryType.MARKET_PRICE, asset_hit

    if has_knowledge_kw:
        return QueryType.KNOWLEDGE, None

    # Fallback: if question has price cues but no identified asset
    has_price_kw = any(kw in q_lower for kw in PRICE_KEYWORDS)
    if has_price_kw:
        return QueryType.MARKET_PRICE, None

    return QueryType.UNKNOWN, None
