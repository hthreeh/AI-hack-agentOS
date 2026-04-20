import json
import re
from typing import Dict, Any, List
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from agent.state import AgentState, SystemInfo, ExecutionLog
from core.llm_client import get_llm
from core.executor import run_ssh_command
from agent.prompts import (
    INTENT_PARSING_PROMPT, 
    TASK_DECOMPOSITION_PROMPT,
    SECURITY_CHECK_PROMPT,
    RESULT_EXPLAIN_PROMPT
)
from agent.security import check_rule_based_security

def clean_json_string(s: str) -> str:
    """清理 LLM 可能带有的 markdown json 块标记"""
    s = s.strip()
    if s.startswith("```json"):
        s = s[7:]
    elif s.startswith("```"):
        s = s[3:]
    if s.endswith("```"):
        s = s[:-3]
    return s.strip()

def preprocess_node(state: AgentState) -> dict:
    """初始化节点，添加用户输入到记忆记录中"""
    user_input = state["user_input"]
    # return state update
    # Note: 这里的 update 会作用于 state。历史记忆采用 add_messages reducer 追加
    return {
        "session_history": [HumanMessage(content=user_input)],
        "task_status": "running",
        "has_error": False,
        "error_info": None,
        "execution_logs": [],   # 清空当前执行日志
        "current_step": 0,
        "retry_count": 0
    }

def perceive_node(state: AgentState) -> dict:
    """环境感知节点: 获取目标主机的操作系统信息"""
    if state.get("system_info"):
        return {} # 暂且不用过期 TTL 判断，假设只拉一次
    
    # 模拟在实际里可以通过 ssh 获取
    res = run_ssh_command("uname -r && cat /etc/os-release | grep PRETTY_NAME")
    if res["success"]:
        lines = res["stdout"].split('\n')
        kernel = lines[0] if len(lines) > 0 else "unknown"
        os_dist = lines[1].split('=')[-1].strip('"') if len(lines) > 1 else "unknown"
        sys_info: SystemInfo = {
            "os_distribution": os_dist,
            "os_version": "unknown",
            "kernel_version": kernel,
            "arch": "unknown",
            "current_user": "root",
            "is_root": True,
            "shell_type": "bash",
            "package_manager": "apt/dpkg(ubuntu)",
            "init_system": "systemd",
            "last_updated_time": None
        }
        return {"system_info": sys_info}
    else:
        # 环境拉取失败
        return {"has_error": True, "error_info": f"环境感知失败: {res['stderr']}"}

def parse_intent_node(state: AgentState) -> dict:
    llm = get_llm()
    prompt = INTENT_PARSING_PROMPT.format(
        system_info=json.dumps(state.get("system_info", {})),
        user_input=state["user_input"]
    )
    
    resp = llm.invoke([SystemMessage(content=prompt)])
    try:
        data = json.loads(clean_json_string(resp.content))
        need_clarify = data.get("intent_confidence", 1.0) < 0.7
        return {
            "intent_result": data,
            "need_user_clarify": need_clarify,
            "clarify_content": data.get("requirement_clarify", "")
        }
    except Exception as e:
        return {"has_error": True, "error_info": f"意图解析JSON失败: {str(e)} -> {resp.content}"}

def clarify_node(state: AgentState) -> dict:
    """生成澄清话语后结束执行"""
    return {
        "final_response": f"遇到了一些混淆，请问可以更详细说明吗？系统反馈：{state.get('clarify_content')}",
        "task_status": "waiting_for_confirm"
    }

def decompose_node(state: AgentState) -> dict:
    llm = get_llm()
    prompt = TASK_DECOMPOSITION_PROMPT.format(
        system_info=json.dumps(state.get("system_info", {})),
        intent_result=json.dumps(state.get("intent_result", {}), ensure_ascii=False)
    )
    resp = llm.invoke([SystemMessage(content=prompt)])
    try:
        tasks = json.loads(clean_json_string(resp.content))
        if not isinstance(tasks, list):
            tasks = [tasks]
        
        return {
            "task_plan": tasks,
            "total_steps": len(tasks),
            "current_step": 0
        }
    except Exception as e:
        return {"has_error": True, "error_info": f"任务拆解JSON失败: {str(e)} -> {resp.content}"}

def security_node(state: AgentState) -> dict:
    """双层风控检查阶段 (仅检查当步命令)"""
    plan = state.get("task_plan", [])
    cur = state.get("current_step", 0)
    
    if cur >= len(plan):
        return {} # 结束了
        
    cmd = plan[cur].get("command", "")
    
    # 第一层
    rule_res = check_rule_based_security(cmd)
    
    if rule_res["risk_level"] == "forbidden":
        return {
            "risk_level": "forbidden",
            "risk_judgement": rule_res["judgement"]
        }
    
    # 第二层 LLM 风控
    llm = get_llm()
    prompt = SECURITY_CHECK_PROMPT.format(
        command=cmd,
        system_info=json.dumps(state.get("system_info", {}))
    )
    resp = llm.invoke([SystemMessage(content=prompt)])
    try:
        data = json.loads(clean_json_string(resp.content))
        rl = data.get("risk_level", "medium")
        if rule_res["risk_level"] == "high" and rl == "low":
            rl = "high" # 优先采纳高风险
            
        return {
            "risk_level": rl,
            "risk_judgement": data.get("risk_judgement", "无明确原因说明")
        }
    except:
        # LLM风控失败则退化保护
        return {
            "risk_level": "high", 
            "risk_judgement": "风控服务异常，降级为高风险状态流转人工。"
        }
        
def human_confirm_node(state: AgentState) -> dict:
    # 这个节点不直接跑逻辑，而是通过 langgraph interrupt 挂起
    # 状态的修改将由外部 resume 时更新 user_confirmed 字段
    if not state.get("user_confirmed"):
        return {"task_status": "cancelled", "final_response": "用户取消了敏感操作执行。"}
    return {}

def execute_node(state: AgentState) -> dict:
    plan = state.get("task_plan", [])
    cur = state.get("current_step", 0)
    cmd = plan[cur].get("command", "")
    
    # 直连执行
    res = run_ssh_command(cmd)
    
    log: ExecutionLog = {
        "step_id": plan[cur].get("step_id", cur),
        "timestamp": None,
        "command": cmd,
        "risk_level": state.get("risk_level", "low"),
        "risk_judgement": state.get("risk_judgement", ""),
        "user_confirmed": state.get("user_confirmed", False),
        "stdout": res["stdout"],
        "stderr": res["stderr"],
        "return_code": res["return_code"],
        "success": res["success"],
        "duration_ms": res["duration_ms"]
    }
    
    return {
        "execution_logs": [log], # update_list 会累加
        "has_error": not res["success"],
        "error_info": res["stderr"] if not res["success"] else None,
        # reset confirm back structure
        "user_confirmed": False 
    }

def error_node(state: AgentState) -> dict:
    rc = state.get("retry_count", 0)
    max_rc = state.get("max_retry_count", 3)
    if rc < max_rc:
        return {"retry_count": rc + 1, "has_error": False, "error_info": None} # 发起重试闭环 (这里简单地消除error 就会跳回安全校验或直接工具执行)
    
    return {"task_status": "failed", "final_response": "任务重试失败上限达到。"}

def explain_node(state: AgentState) -> dict:
    llm = get_llm()
    prompt = RESULT_EXPLAIN_PROMPT.format(
        has_error=state.get("task_status") == "failed" or state.get("has_error", False),
        execution_logs=json.dumps(state.get("execution_logs", []), ensure_ascii=False)
    )
    resp = llm.invoke([SystemMessage(content=prompt)])
    
    return {
        "final_response": resp.content,
        "task_status": "success" if not state.get("has_error") else "failed",
        "session_history": [AIMessage(content=resp.content)]  # 输出保存入历史记录
    }
