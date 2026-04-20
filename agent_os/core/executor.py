import subprocess
import os
import time

def run_ssh_command(command: str) -> dict:
    """在靶机主机上执行 SSH 命令，返回 stdout, stderr, returncode 以及执行时长
    
    靶机信息由配置决定，默认是 192.168.161.53，免密。
    """
    ssh_host = os.environ.get("TARGET_HOST", "192.168.161.53")
    ssh_user = os.environ.get("TARGET_USER", "root") # 默认尝试 root
    
    start_time = time.time()
    
    try:
        # 使用 subprocess 构建 ssh 执行隔离
        # -o BatchMode=yes 禁用所有交互式提示（如密码）确保非阻塞
        ssh_cmd = [
            "ssh",
            "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=no",
            f"{ssh_user}@{ssh_host}",
            command
        ]
        
        result = subprocess.run(
            ssh_cmd,
            capture_output=True,
            text=True,
            timeout=30  # 增加了默认超时拦截
        )
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "return_code": result.returncode,
            "duration_ms": duration_ms
        }
        
    except subprocess.TimeoutExpired:
        duration_ms = int((time.time() - start_time) * 1000)
        return {
            "success": False,
            "stdout": "",
            "stderr": "Execution Timeout (30s)",
            "return_code": 124,
            "duration_ms": duration_ms
        }
    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "return_code": -1,
            "duration_ms": duration_ms
        }
