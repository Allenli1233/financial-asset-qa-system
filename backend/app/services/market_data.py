"""
Market data service using yfinance.
All asset-related queries must go through here — never hallucinate prices.

Rate-limit strategy:
  - Primary: fast_info  (single lightweight request, least likely to 429)
  - Fallback: history("2d")  (also lightweight)
  - Avoid: t.info  (triggers multiple sub-requests, most likely to 429)
"""
import json
import logging
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

# Keys are lowercased; resolve_ticker() lowercases before lookup.
TICKER_ALIASES: dict[str, str] = {
    "阿里巴巴": "BABA", "阿里": "BABA", "alibaba": "BABA", "baba": "BABA",
    "腾讯": "0700.HK", "tencent": "0700.HK",
    "特斯拉": "TSLA", "tesla": "TSLA", "tsla": "TSLA",
    "苹果": "AAPL", "apple": "AAPL", "aapl": "AAPL",
    "谷歌": "GOOGL", "google": "GOOGL", "alphabet": "GOOGL", "googl": "GOOGL",
    "微软": "MSFT", "microsoft": "MSFT", "msft": "MSFT",
    "英伟达": "NVDA", "nvidia": "NVDA", "nvda": "NVDA",
    "亚马逊": "AMZN", "amazon": "AMZN", "amzn": "AMZN",
    "meta": "META", "facebook": "META",
    "比亚迪": "1211.HK", "byd": "1211.HK",
    "京东": "JD", "jd": "JD",
    "拼多多": "PDD", "pdd": "PDD", "pinduoduo": "PDD",
    "网易": "NTES", "netease": "NTES", "ntes": "NTES",
    "百度": "BIDU", "baidu": "BIDU", "bidu": "BIDU",
}

# Returned in `error` field when data is unavailable
ERR_RATE_LIMIT = "rate_limit"
ERR_NO_DATA = "no_data"
ERR_UNKNOWN = "unknown_error"


def resolve_ticker(raw: str) -> str:
    normalized = raw.strip().lower()
    return TICKER_ALIASES.get(normalized, raw.strip().upper())


def _err(ticker: str, code: str, msg: str) -> dict:
    return {"ticker": ticker, "error": code, "error_message": msg}


def _is_rate_limit(exc: Exception) -> bool:
    s = str(exc)
    return "429" in s or "Too Many Requests" in s or "rate limit" in s.lower()


def get_current_price(ticker: str) -> dict:
    """
    Fetch current price using fast_info (lightweight).
    Falls back to the last close from history("2d") if fast_info gives no price.
    """
    t = yf.Ticker(ticker)

    # --- Primary: fast_info (single request, much lighter than t.info) ---
    try:
        fi = t.fast_info
        price = fi.last_price
        prev_close = getattr(fi, "previous_close", None) or getattr(fi, "regular_market_previous_close", None)
        currency = getattr(fi, "currency", "USD") or "USD"
        market_cap = getattr(fi, "market_cap", None)
        exchange = getattr(fi, "exchange", None)

        change_pct = None
        if price and prev_close and prev_close != 0:
            change_pct = round((price - prev_close) / prev_close * 100, 2)

        if price:
            return {
                "ticker": ticker,
                "name": ticker,  # fast_info has no display name; use ticker
                "price": round(float(price), 4),
                "currency": str(currency),
                "change_pct_today": change_pct,
                "market_cap": int(market_cap) if market_cap else None,
                "exchange": str(exchange) if exchange else None,
                "timestamp": datetime.utcnow().isoformat(),
                "source": "fast_info",
            }
        # price was None — fall through to history fallback
        logger.warning(f"fast_info returned no price for {ticker}, trying history fallback")

    except Exception as exc:
        if _is_rate_limit(exc):
            logger.warning(f"Rate limited on fast_info for {ticker}: {exc}")
            return _err(ticker, ERR_RATE_LIMIT,
                        "Yahoo Finance 数据源当前限流（429），请等待 1-2 分钟后重试。")
        logger.warning(f"fast_info failed for {ticker}: {exc}, trying history fallback")

    # --- Fallback: derive price from recent history (also lightweight) ---
    try:
        hist = t.history(period="5d")
        if hist.empty:
            return _err(ticker, ERR_NO_DATA, f"未找到 {ticker} 的价格数据，请确认股票代码是否正确。")

        last_row = hist.iloc[-1]
        prev_row = hist.iloc[-2] if len(hist) >= 2 else None
        price = round(float(last_row["Close"]), 4)
        prev_close = round(float(prev_row["Close"]), 4) if prev_row is not None else None
        change_pct = None
        if prev_close and prev_close != 0:
            change_pct = round((price - prev_close) / prev_close * 100, 2)

        return {
            "ticker": ticker,
            "name": ticker,
            "price": price,
            "currency": "USD",
            "change_pct_today": change_pct,
            "market_cap": None,
            "exchange": None,
            "timestamp": datetime.utcnow().isoformat(),
            "source": "history_fallback",
        }

    except Exception as exc:
        if _is_rate_limit(exc):
            return _err(ticker, ERR_RATE_LIMIT,
                        "Yahoo Finance 数据源当前限流（429），请等待 1-2 分钟后重试。")
        logger.exception(f"history fallback also failed for {ticker}: {exc}")
        return _err(ticker, ERR_UNKNOWN, f"获取 {ticker} 价格时发生错误：{type(exc).__name__}")


def get_historical_prices(ticker: str, days: int = 30) -> dict:
    """Fetch OHLCV history and compute performance metrics."""
    try:
        end = datetime.utcnow()
        start = end - timedelta(days=days + 7)  # buffer for weekends/holidays

        t = yf.Ticker(ticker)
        hist: pd.DataFrame = t.history(
            start=start.strftime("%Y-%m-%d"),
            end=end.strftime("%Y-%m-%d"),
        )

        if hist.empty:
            return _err(ticker, ERR_NO_DATA,
                        f"未找到 {ticker} 的历史数据，请确认股票代码是否正确。")

        hist = hist.tail(days)
        records = [
            {
                "date": date.strftime("%Y-%m-%d"),
                "open": round(float(row["Open"]), 4),
                "high": round(float(row["High"]), 4),
                "low": round(float(row["Low"]), 4),
                "close": round(float(row["Close"]), 4),
                "volume": int(row["Volume"]),
            }
            for date, row in hist.iterrows()
        ]

        first_close = records[0]["close"]
        last_close = records[-1]["close"]
        period_change_pct = (
            round((last_close - first_close) / first_close * 100, 2) if first_close else None
        )
        up_days = sum(1 for i in range(1, len(records)) if records[i]["close"] > records[i - 1]["close"])
        down_days = sum(1 for i in range(1, len(records)) if records[i]["close"] < records[i - 1]["close"])

        if period_change_pct is not None:
            if period_change_pct > 5:   trend = "明显上涨"
            elif period_change_pct > 1: trend = "小幅上涨"
            elif period_change_pct < -5: trend = "明显下跌"
            elif period_change_pct < -1: trend = "小幅下跌"
            else:                        trend = "横盘震荡"
        else:
            trend = "未知"

        return {
            "ticker": ticker,
            "period_days": len(records),
            "start_date": records[0]["date"],
            "end_date": records[-1]["date"],
            "start_price": first_close,
            "end_price": last_close,
            "period_change_pct": period_change_pct,
            "max_price": max(r["close"] for r in records),
            "min_price": min(r["close"] for r in records),
            "up_days": up_days,
            "down_days": down_days,
            "trend_summary": trend,
            "records": records,
        }

    except Exception as exc:
        if _is_rate_limit(exc):
            return _err(ticker, ERR_RATE_LIMIT,
                        "Yahoo Finance 数据源当前限流（429），请等待 1-2 分钟后重试。")
        # JSONDecodeError or other parse failures
        if isinstance(exc, (json.JSONDecodeError, ValueError)):
            return _err(ticker, ERR_NO_DATA,
                        f"Yahoo Finance 返回了无效响应，可能是临时网络问题，请稍后重试。")
        logger.exception(f"get_historical_prices failed for {ticker}: {exc}")
        return _err(ticker, ERR_UNKNOWN, f"获取历史数据时发生错误：{type(exc).__name__}")


def get_7d_and_30d_performance(ticker: str) -> dict:
    """Return both 7-day and 30-day metrics in one call."""
    data_30 = get_historical_prices(ticker, days=35)
    if "error" in data_30:
        return data_30

    records = data_30["records"]
    records_7 = records[-7:] if len(records) >= 7 else records

    def _metrics(recs: list[dict]) -> dict:
        if not recs:
            return {}
        fc, lc = recs[0]["close"], recs[-1]["close"]
        chg = round((lc - fc) / fc * 100, 2) if fc else None
        up = sum(1 for i in range(1, len(recs)) if recs[i]["close"] > recs[i - 1]["close"])
        dn = sum(1 for i in range(1, len(recs)) if recs[i]["close"] < recs[i - 1]["close"])
        return {
            "start_date": recs[0]["date"],
            "end_date": recs[-1]["date"],
            "start_price": fc,
            "end_price": lc,
            "change_pct": chg,
            "up_days": up,
            "down_days": dn,
        }

    return {
        "ticker": ticker,
        "7d": _metrics(records_7),
        "30d": _metrics(records),
        "records_30d": records,
    }
