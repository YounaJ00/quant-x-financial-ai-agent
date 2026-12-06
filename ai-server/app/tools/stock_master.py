from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict


@dataclass(frozen=True)
class StockInfo:
    ticker: str
    name_kr: str
    name_en: str
    market: str
    sector: str


STOCK_MASTER: dict[str, StockInfo] = {
    "005930": StockInfo("005930", "삼성전자", "Samsung Electronics", "KOSPI", "IT"),
    "000660": StockInfo("000660", "SK하이닉스", "SK Hynix", "KOSPI", "IT"),
    "035720": StockInfo("035720", "카카오", "Kakao", "KOSPI", "Comm."),
    "035420": StockInfo("035420", "NAVER", "Naver", "KOSPI", "Comm."),
    "005380": StockInfo("005380", "현대차", "Hyundai Motor", "KOSPI", "Industrials"),
    "051910": StockInfo("051910", "LG화학", "LG Chem", "KOSPI", "Materials"),
    "068270": StockInfo("068270", "셀트리온", "Celltrion", "KOSPI", "Healthcare"),
    "207940": StockInfo("207940", "삼성바이오로직스", "Samsung Biologics", "KOSPI", "Healthcare"),
    "373220": StockInfo("373220", "LG에너지솔루션", "LG Energy Solution", "KOSPI", "Industrials"),
    "000270": StockInfo("000270", "기아", "Kia", "KOSPI", "Industrials"),
}

MAX_SEARCH_RESULTS = 10


class StockSearchParams(BaseModel):
    # 모르는 인자를 조용히 버리지 않는다. Agent가 이름을 틀리면 틀렸다고 알려야 한다.
    model_config = ConfigDict(extra="forbid")

    query: str


def search_stock(query: str) -> list[dict[str, str]]:
    keyword = query.strip()
    matched_stocks = [
        stock
        for stock in STOCK_MASTER.values()
        if keyword == stock.ticker
        or keyword in stock.name_kr
        or keyword.lower() in stock.name_en.lower()
    ]
    return [
        {
            "ticker": stock.ticker,
            "nameKr": stock.name_kr,
            "market": stock.market,
            "sector": stock.sector,
        }
        for stock in matched_stocks[:MAX_SEARCH_RESULTS]
    ]
