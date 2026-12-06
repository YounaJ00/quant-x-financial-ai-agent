from .gateway import ToolGateway, ToolSpec
from .kill_switch import KillSwitch
from .stock_master import StockSearchParams, search_stock


# 주문 Tool은 등록하지 않는다. 주문은 사람 승인 뒤 Spring Boot만 실행한다.
def create_tool_gateway(kill_switch: KillSwitch) -> ToolGateway:
    gateway = ToolGateway(kill_switch)
    gateway.register(
        ToolSpec(
            name="search_stock",
            func=search_stock,
            required_scopes=frozenset({"STOCK_MASTER_READ"}),
            description="종목명 또는 티커로 종목 검색",
            params_model=StockSearchParams,
        )
    )
    return gateway
