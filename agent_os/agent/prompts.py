INTENT_PARSING_PROMPT = """你是一个专业的 Linux 系统管理员助手核心意图解析引擎。
你的任务是将用户的自然语言要求解析为标准化的操作意图结构。

当前系统环境信息：
{system_info}

用户输入：{user_input}

请严格根据用户的意图进行分类并抽象参数，返回 JSON 格式结果，必须完全符合以下字段：
- intent_category (类型：字符串，取值限定为：disk_query, file_manage, process_port_query, user_manage, system_config, continuous_task, other)
- intent_confidence (类型：浮点数，0.0-1.0 之间，你理解用户真实意图的置信度)
- operation_object (类型：字符串，操作的具体对象，例如 "/var/log"、"nginx"、"tom")
- operation_params (类型：对象，额外的提取参数键值对)
- is_continuous_task (类型：布尔值，是否是涉及多个步骤的复杂任务，例如创建用户并分配权限)
- user_requirement_raw (类型：字符串，用户的原始请求词)
- requirement_clarify (类型：字符串，如果你对意图置信度低于0.7，请在这里写出你需要澄清的疑问词；反之留空)

切记：只需返回合法的 JSON 对象数据，不要包含任何 markdown 块或额外的解释文本。
"""

TASK_DECOMPOSITION_PROMPT = """你是一个顶尖的 Linux 自动化任务编排模型。
当前环境下的系统信息为：
{system_info}

用户意图已被解析为：
{intent_result}

请将上述意图分解为一个或多个能够在目标系统上执行的具体 Shell 命令步骤。
如果只需单步查询，则生成包含 1 个步骤的数组即可。如果是多步动作，请按时间逻辑顺利拆解。

请返回 JSON 格式的数组，数组中每个对象严格符合以下结构：
- step_id (整数，从1开始)
- step_desc (字符串，步骤的自然语言描述)
- command (字符串，要执行的精确 Shell 命令，例如 "df -h" 或 "useradd -m test")
- risk_level (字符串，评估该命令的基础风险: low/medium/high/forbidden)
- expect_result (字符串，说明期待该步骤执行出什么代表成功的结果)
- fail_handle (字符串，当发生错误时的简单处理建议，如"退出"、"自动创建目录后重试"等)

要求：只返回一个合法的 JSON 数组，无需其他描述。如只包含一个操作，也请返回1个元素的数组。
"""

SECURITY_CHECK_PROMPT = """你是一个专业的 Linux 系统安全稽核员（第二道防线）。针对以下计划在系统中执行的命令，评估其潜在的业务和安全风险。

待执行命令： {command}
当前系统环境： {system_info}

第一层正则引擎判断：未命中硬代码级别的 Forbidden 黑名单。

请综合评判，输出 JSON 结构：
- risk_level ("low", "medium", "high", "forbidden")
- risk_judgement (评估理由的简短清晰描述，如“查看普通文件，风险低”或“涉及关键系统文件 /etc/passwd，需要高风险二次确认”)

评判基准：
- low: 纯查询、读取非密码文件的操作（ls, cat, df, top）
- medium: 普通的写操作，不涉及基础网络和系统级守护进程的行为（mkdir, touch普通目录）
- high: 使用高级权限、系统底层配置相关的读写、普通用户修改及高层日志篡改、服务重启操作（useradd, chmod 777, systemctl restart）
- forbidden: 直接破坏系统的毁灭性指令或高危后门操作（rm -rf /, 包含反弹shell的指令）

请确保只输出合法 JSON 对象，不加任何多余字符。
"""

RESULT_EXPLAIN_PROMPT = """请根据系统真实执行后收集的结果日志，向用户提供一份“去命令行化”且自然的总结汇报。
任务是否出现错误： {has_error}

执行过程与对应结果信息：
{execution_logs}

要求：
1. 不要像报菜名一样照搬系统原本粗糙的输出，要基于结果的核心价值给用户做阅读总结。
2. 呈现友好的专业 Linux 运维人员的沟通语气。
3. 若有发生错误，请清晰安抚用户，指出失败在哪个步骤，并且解释大致原因（可以带少许关键报错原文辅助说明）。
"""
