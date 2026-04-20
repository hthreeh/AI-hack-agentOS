from langgraph.graph import StateGraph, START, END
from agent.state import AgentState
from agent.nodes import (
    preprocess_node, perceive_node, parse_intent_node, clarify_node,
    decompose_node, security_node, human_confirm_node, execute_node,
    error_node, explain_node
)

def route_after_intent(state: AgentState) -> str:
    if state.get("need_user_clarify"):
        return "clarify"
    return "decompose"

def route_after_security(state: AgentState) -> str:
    level = state.get("risk_level", "medium")  # 默认medium偏向于安全防护
    if level == "forbidden":
        # 强制终止
        state["has_error"] = True
        state["task_status"] = "failed"
        return "explain"
    if level in ["high", "medium"]:
        return "human_confirm"
    return "execute"

def route_after_confirm(state: AgentState) -> str:
    if state.get("user_confirmed"):
        return "execute"
    state["has_error"] = True
    return "explain"

def route_after_execute(state: AgentState) -> str:
    if state.get("has_error"):
        return "error"
    
    cur = state.get("current_step", 0)
    total = state.get("total_steps", 1)
    
    # 执行成功，推进步骤
    cur += 1
    state["current_step"] = cur
    
    if cur < total and state.get("task_status") not in ["failed", "cancelled"]:
        return "security"
    return "explain"

def route_after_error(state: AgentState) -> str:
    if state.get("task_status") == "failed":
        return "explain"
    return "execute"

def create_agent_graph():
    builder = StateGraph(AgentState)
    
    # 注册节点
    builder.add_node("preprocess", preprocess_node)
    builder.add_node("perceive", perceive_node)
    builder.add_node("parse_intent", parse_intent_node)
    builder.add_node("clarify", clarify_node)
    builder.add_node("decompose", decompose_node)
    builder.add_node("security", security_node)
    builder.add_node("human_confirm", human_confirm_node)
    builder.add_node("execute", execute_node)
    builder.add_node("error", error_node)
    builder.add_node("explain", explain_node)
    
    # 建立边
    builder.add_edge(START, "preprocess")
    builder.add_edge("preprocess", "perceive")
    builder.add_edge("perceive", "parse_intent")
    
    builder.add_conditional_edges(
        "parse_intent",
        route_after_intent,
        {"clarify": "clarify", "decompose": "decompose"}
    )
    
    builder.add_edge("clarify", END)
    
    builder.add_edge("decompose", "security")
    
    builder.add_conditional_edges(
        "security",
        route_after_security,
        {"explain": "explain", "human_confirm": "human_confirm", "execute": "execute"}
    )
    
    builder.add_conditional_edges(
        "human_confirm",
        route_after_confirm,
        {"execute": "execute", "explain": "explain"}
    )
    
    builder.add_conditional_edges(
        "execute",
        route_after_execute,
        {"error": "error", "security": "security", "explain": "explain"}
    )
    
    builder.add_conditional_edges(
        "error",
        route_after_error,
        {"explain": "explain", "execute": "execute"}
    )
    
    builder.add_edge("explain", END)
    
    # 设置 checkpoint 和 interrupt (必须有 saver 才能在 human_confirm 等待)
    from langgraph.checkpoint.memory import MemorySaver 
    # 此处为简单起见开发阶段也可使用 MemorySaver，后续按照规划提供 sqlite
    # 因为比赛需要持久化能力，后续可以在主函数 app.py 初始化时传参切换
    
    return builder.compile(
        checkpointer=MemorySaver(),
        interrupt_before=["human_confirm"]
    )
