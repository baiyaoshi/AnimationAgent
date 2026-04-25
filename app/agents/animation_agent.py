import os
from typing import Annotated, List
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, BaseMessage, SystemMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

# 导入工具
from app.tools.tracemoe_search import tracemoe_search
from app.tools.web_search import web_search
from app.utils.oss import upload_base64_to_oss

load_dotenv()


tools = [web_search, tracemoe_search]
model = init_chat_model(
    model="deepseek-chat",
    base_url=os.getenv("OPENAI_BASE_URL"),
    api_key=os.getenv("DEEPSEEK_API_KEY")
).bind_tools(tools)

# 状态定义
class AgentState(TypedDict):
    # 这里存储的是原始消息，包含 Base64，用于 UI 显示
    messages: Annotated[List[BaseMessage], add_messages]

# 节点逻辑
def process_input_node(state: AgentState):
    """
    这个节点现在只负责上传 OSS，但不替换掉原始消息里的图片。
    """
    messages = state["messages"]
    if not messages: return {"messages": []}

    last_msg = messages[-1]

    if isinstance(last_msg, HumanMessage) and isinstance(last_msg.content, list):
        for part in last_msg.content:
            # 找到图片部分并上传，拿到 URL
            if part.get("type") == "image":
                raw_data = part.get("data")
                if raw_data:
                    url = upload_base64_to_oss(raw_data)
                    # 【关键】把 URL 塞进这个 Part 的额外字段里，不破坏原有结构
                    part["oss_url"] = url
                    print(f"--- 图片已预处理，URL: {url} ---")
    return {"messages": [last_msg]}


def call_model(state: AgentState):
    """
        发送给模型的消息是纯文本，
    """
    system_prompt = SystemMessage(content="你是一个动漫专家。用户会提供图片URL，请调用工具识别。")

    cleaned_messages = []
    for m in state["messages"]:
        if isinstance(m, HumanMessage) and isinstance(m.content, list):
            #把列表内容合成一段纯文本
            combined_text = ""
            for part in m.content:
                if part.get("type") == "text":
                    combined_text += part.get("text", "")
                elif part.get("type") == "image":
                    # 从我们刚才塞入的字段里拿URL
                    url = part.get("oss_url", "未生成成功")
                    combined_text += f"\n[图片链接: {url}]\n"
            # 构造一条临时的纯文本消息发给模型
            cleaned_messages.append(HumanMessage(content=combined_text))
        else:
            cleaned_messages.append(m)

    # invoke这一刻，DeepSeek 只看到了文本和URL
    response = model.invoke([system_prompt] + cleaned_messages)
    return {"messages": [response]}


# 构建Graph
workflow = StateGraph(AgentState)

workflow.add_node("transform_input", process_input_node)
workflow.add_node("agent", call_model)
workflow.add_node("tools", ToolNode(tools))

workflow.add_edge(START, "transform_input")
workflow.add_edge("transform_input", "agent")


def should_continue(state: AgentState):
    last_msg = state["messages"][-1]
    if last_msg.tool_calls: return "tools"
    return END


workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

agent = workflow.compile()