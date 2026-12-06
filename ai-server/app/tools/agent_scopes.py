# docs/AGENT_PERMISSION_MATRIX.md §2와 같은 표다.
# scope는 호출하는 쪽이 보내는 값이 아니라 서버가 Agent ID로 정한다.
# ACCOUNT_READ와 ORDER_WRITE는 어느 Agent에게도 주지 않는다.
AGENT_SCOPES: dict[str, frozenset[str]] = {
    "research-agent": frozenset({"RAG_READ", "WEB_SEARCH", "REPORT_READ"}),
    "market-analyst-agent": frozenset({"MARKET_DATA_READ", "STOCK_MASTER_READ", "REPORT_READ"}),
    "risk-reviewer-agent": frozenset({"RAG_READ", "MARKET_DATA_READ", "REPORT_READ"}),
    "report-writer-agent": frozenset({"RAG_READ", "REPORT_READ", "REPORT_WRITE"}),
    "manager-agent": frozenset({"REPORT_READ"}),
}


def find_agent_scopes(agent_id: str) -> frozenset[str]:
    return AGENT_SCOPES.get(agent_id, frozenset())
