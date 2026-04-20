import os
import uuid
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

from agent.graph import create_agent_graph

load_dotenv()

def main():
    console = Console()
    console.print(Panel.fit("[bold green]🤖 AI Hackathon OS Agent[/bold green]\n输入自然语言指令来管理您的 Linux 环境 (输入 'exit' 退出)", border_style="green"))
    
    # 比赛要求追踪记录，生成会话ID
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    app = create_agent_graph()
    
    while True:
        try:
            user_input = Prompt.ask("\n[bold cyan]USER[/bold cyan]")
            if user_input.strip().lower() in ['exit', 'quit']:
                break
            if not user_input.strip():
                continue
                
            state_input = {"user_input": user_input}
            
            # 使用流式输出以捕获代理节点的流转状态
            for event in app.stream(state_input, config=config):
                for node_name, node_state in event.items():
                    # 进度提示
                    if node_name == "parse_intent":
                        console.print(f"[dim]🔄 已识别核心意图...[/dim]")
                    elif node_name == "decompose":
                        total = node_state.get('total_steps', 1)
                        console.print(f"[dim]🛠️ 任务已拆解为 {total} 步，正在进行安全稽核...[/dim]")
                    elif node_name == "execute":
                        # 打印当步日志
                        logs = node_state.get("execution_logs", [])
                        if logs:
                            log = logs[-1]
                            console.print(f"[dim]▶️ 执行命令: {log['command']} (耗时: {log['duration_ms']}ms)[/dim]")
            
            # 判断是否中断等待确认 (人在回路)
            current_state = app.get_state(config)
            next_nodes = current_state.next
            
            while "human_confirm" in next_nodes:
                # 获取当前风险信息
                state_data = current_state.values
                risk = state_data.get("risk_level")
                judge = state_data.get("risk_judgement")
                
                panel_color = "red" if risk == "high" else "yellow"
                console.print(Panel(
                    f"[bold]风险等级: {risk.upper()}[/bold]\n[italic]原因: {judge}[/italic]\n\n该操作被拦截，是否确认放行？",
                    title="⚠️ 安全风控告警",
                    border_style=panel_color
                ))
                
                is_confirm = Confirm.ask("[bold red]确认执行?[/bold red]")
                
                # 恢复执行图，并提交 user_confirmed 增量修改
                for event in app.stream({"user_confirmed": is_confirm}, config=config):
                    for node_name, node_state in event.items():
                        if node_name == "execute":
                            logs = node_state.get("execution_logs", [])
                            if logs:
                                log = logs[-1]
                                console.print(f"[dim]▶️ 执行命令: {log['command']} (耗时: {log['duration_ms']}ms)[/dim]")
                
                # 更新状态
                current_state = app.get_state(config)
                next_nodes = current_state.next
            
            # 完整输出
            final_data = app.get_state(config).values
            if final_data.get("final_response"):
                console.print(f"\n[bold magenta]AGENT:[/bold magenta]")
                console.print(final_data["final_response"])
                
        except KeyboardInterrupt:
            console.print("\n[dim]检测到中断，退出系统...[/dim]")
            break
        except Exception as e:
            console.print(f"\n[bold red]发生系统错误:[/bold red] {str(e)}")

if __name__ == "__main__":
    main()
