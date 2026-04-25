from langchain.tools import tool
from langchain_tavily import TavilySearch


@tool
def web_search(query: str):
    """
    使用 Tavily 搜索引擎查找信息。
    """
    search = TavilySearch(
        max_results=10,
        topic="general"
    )
    return search.invoke(query)