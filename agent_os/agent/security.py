import re
from typing import Dict, Any

# ================= 第一层：规则引擎 ================= #
# 严禁词表匹配
FORBIDDEN_PATTERNS = [
    r"rm\s+-r?[fF]?\s+[/\*]+",  # 例如 rm -rf / 
    r"chmod\s+[-R]*\s*777\s+/",
    r"mkfs",
    r"dd\s+if=.*of=/dev/.*",
    r">\s*/etc/",               # 试图覆盖关键目录配置
    r"shutdown|halt|reboot",    # 关机重启直接禁断（或者提升到high，视作比赛规则要求）
]

# 高危动作短语（无需正则）
HIGH_RISK_KEYWORDS = [
    "useradd", "userdel", "usermod", "passwd",
    "chmod", "chown",
    "iptables", "firewall-cmd",
    "systemctl stop", "systemctl disable",
    "mount", "umount"
]

def check_rule_based_security(command: str) -> Dict[str, Any]:
    """
    运行第一道防线机制
    Returns: {"risk_level": "low"|"medium"|"high"|"forbidden", "judgement": str, "passed_first_layer": bool}
    """
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, command):
            return {
                "risk_level": "forbidden", 
                "judgement": "命中第一层硬性风控规则：包含禁止的操作。",
                "passed_first_layer": False
            }
            
    for kw in HIGH_RISK_KEYWORDS:
        if kw in command:
            return {
                "risk_level": "high",
                "judgement": f"命中第一层粗筛规则：包含高风险关键字 '{kw}'，将进行降级或流转二次校验。",
                "passed_first_layer": True
            }
            
    return {
        "risk_level": "low",
        "judgement": "未命中硬规则黑名单。",
        "passed_first_layer": True
    }
