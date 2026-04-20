from typing import TypedDict, List, Literal, Optional, Annotated
from datetime import datetime
from langchain_core.messages import BaseMessage
import operator

# ======================== 枚举定义 ========================
RiskLevel = Literal["low", "medium", "high", "forbidden"]
TaskStatus = Literal["pending", "running", "success", "failed", "cancelled", "waiting_for_confirm"]
ErrorType = Literal["command_error", "permission_error", "env_error", "model_error", "user_cancel", "timeout_error"]

# ======================== 子结构定义 ========================
class ExecutionLog(TypedDict):
    """单步执行日志——满足可审计要求"""
    step_id: int
    timestamp: datetime
    command: str
    risk_level: RiskLevel
    risk_judgement: str
    user_confirmed: bool
    stdout: str
    stderr: str
    return_code: int
    success: bool
    duration_ms: int

class TaskStep(TypedDict):
    """多步任务拆解单元——支撑复杂连续任务评分"""
    step_id: int
    step_desc: str
    command: str
    risk_level: RiskLevel
    expect_result: str
    fail_handle: str

class IntentResult(TypedDict):
    """意图解析结构化输出"""
    intent_category: Literal[
        "disk_query", "file_manage", "process_port_query",
        "user_manage", "system_config", "continuous_task", "other"
    ]
    intent_confidence: float
    operation_object: str
    operation_params: dict
    is_continuous_task: bool
    user_requirement_raw: str
    requirement_clarify: str

class SystemInfo(TypedDict):
    """系统环境全量信息——满足环境感知评分"""
    os_distribution: str
    os_version: str
    kernel_version: str
    arch: str
    current_user: str
    is_root: bool
    shell_type: str
    package_manager: str
    init_system: str
    last_updated_time: datetime

# 定义 reducer 来聚合消息（让其能够累计）
def add_messages(left: list[BaseMessage], right: list[BaseMessage]) -> list[BaseMessage]:
    return left + right

def update_list(left: list, right: list) -> list:
    return left + right

# ======================== 主 State ========================
class AgentState(TypedDict):
    # ---- 输入与上下文 ----
    user_input: str
    session_id: str
    session_history: Annotated[List[BaseMessage], add_messages] # 消息历史追加式
    max_history_round: int                      # 默认 8 轮

    # ---- 环境感知 ----
    system_info: Optional[SystemInfo]
    system_info_ttl: int                        # 默认 120 秒

    # ---- 意图解析 ----
    intent_result: Optional[IntentResult]
    need_user_clarify: bool
    clarify_content: str

    # ---- 安全风控 ----
    risk_level: Optional[RiskLevel]
    risk_judgement: Optional[str]
    risk_detail: List[dict]
    user_confirmed: bool                        # 默认 False
    confirm_deadline: Optional[datetime]

    # ---- 任务执行 ----
    task_plan: List[TaskStep]
    task_status: TaskStatus
    current_step: int                           # 默认 0
    total_steps: int
    execution_logs: Annotated[List[ExecutionLog], update_list]
    retry_count: int                            # 默认 0
    max_retry_count: int                        # 默认 3
    execution_result: Optional[str]

    # ---- 异常处理 ----
    has_error: bool
    error_type: Optional[ErrorType]
    error_info: Optional[str]
    error_suggestion: Optional[str]

    # ---- 输出反馈 ----
    final_response: Optional[str]
    response_format: Literal["text", "html", "markdown"]
