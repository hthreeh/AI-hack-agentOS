import os
from langchain_anthropic import ChatAnthropic

def get_llm(model_name: str = "abab6.5-chat", temperature: float = 0.01) -> ChatAnthropic:
    """获取 MiniMAX/Anthropic 大模型客户端。
    支持通过环境变量覆盖 base_url 从而接入兼容格式的其他模型。
    """
    # 默认尝试从环境变量中读取配置，没读到则使用默认值
    base_url = os.environ.get("ANTHROPIC_BASE_URL", "https://api.minimax.chat/v1")
    api_key = os.environ.get("ANTHROPIC_API_KEY", "your-minimax-api-key")
    
    return ChatAnthropic(
        model=model_name, # MiniMax 的模型名，例如 abab6.5s-chat
        temperature=temperature,
        anthropic_api_key=api_key,
        anthropic_api_url=base_url,
        max_tokens=4096
    )
