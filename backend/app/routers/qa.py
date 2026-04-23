import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.query_router import route_query, QueryType
from app.services.market_data import resolve_ticker
from app.services import answer_builder

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["qa"])


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    query_type: str
    ticker: str | None = None
    data: dict = {}
    context_chunks: list[dict] = []


def _market_error_answer(error_code: str, error_message: str, ticker: str) -> str:
    """Convert a market data error dict into a user-facing Chinese answer."""
    if error_code == "rate_limit":
        return (
            f"**⚠️ 数据源暂时限流**\n\n"
            f"{error_message}\n\n"
            f"> 提示：Yahoo Finance 免费接口对高频请求有限制。"
            f"请等待 1-2 分钟后重新提问。"
        )
    if error_code == "no_data":
        return (
            f"**❌ 未找到数据**\n\n"
            f"{error_message}\n\n"
            f"请检查股票代码 **{ticker}** 是否正确，或尝试使用标准 ticker 符号（如 BABA、TSLA）。"
        )
    return (
        f"**❌ 数据获取失败**\n\n"
        f"{error_message}\n\n"
        f"请稍后重试，或联系管理员。"
    )


@router.post("/ask", response_model=AskResponse)
async def ask(req: AskRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    query_type, raw_ticker = route_query(question)
    ticker = resolve_ticker(raw_ticker) if raw_ticker else None

    logger.info(f"Query routed: type={query_type}, ticker={ticker}, question={question!r}")

    try:
        if query_type == QueryType.MARKET_PRICE and ticker:
            result = await answer_builder.answer_market_price(question, ticker)
        elif query_type == QueryType.MARKET_HISTORY and ticker:
            result = await answer_builder.answer_market_history(question, ticker)
        elif query_type == QueryType.MARKET_ANALYSIS and ticker:
            result = await answer_builder.answer_market_analysis(question, ticker)
        elif query_type == QueryType.KNOWLEDGE:
            result = await answer_builder.answer_knowledge(question)
        else:
            result = await answer_builder.answer_unknown(question)

    except Exception as exc:
        # Unexpected errors: log fully, but still return 200 with a safe message.
        # 500s cause the frontend to lose the structured JSON it expects.
        logger.exception(f"Unexpected error processing question: {exc}")
        return AskResponse(
            answer=(
                "**⚠️ 系统处理出错**\n\n"
                f"发生了一个未预期的错误：`{type(exc).__name__}`\n\n"
                "请稍后重试。如果问题持续出现，请检查后端日志。"
            ),
            query_type=query_type.value if query_type else "unknown",
            ticker=ticker,
        )

    # Market data functions return {"error": ..., "error_message": ...} on failure.
    # Detect this here and convert to a human-readable answer instead of forwarding raw data.
    data = result.get("data", {})
    if isinstance(data, dict) and "error" in data:
        answer = _market_error_answer(
            data["error"], data.get("error_message", ""), ticker or ""
        )
        return AskResponse(
            answer=answer,
            query_type=result["type"],
            ticker=ticker,
            data=data,
        )

    # Also catch error dicts nested in performance data (e.g. answer_market_history)
    perf = data.get("performance") or data
    if isinstance(perf, dict) and "error" in perf:
        answer = _market_error_answer(
            perf["error"], perf.get("error_message", ""), ticker or ""
        )
        return AskResponse(
            answer=answer,
            query_type=result["type"],
            ticker=ticker,
            data=data,
        )

    return AskResponse(
        answer=result["answer"],
        query_type=result["type"],
        ticker=ticker,
        data=data,
        context_chunks=result.get("context_chunks", []),
    )


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/rag/rebuild")
async def rebuild_rag():
    from app.services.rag import build_index
    build_index(force_rebuild=True)
    return {"status": "rebuilt"}
