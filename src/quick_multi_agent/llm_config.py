from langchain_openai import ChatOpenAI
gemma_model="gemma4-gpu-16k:latest"
qwen_model="qwen30-moe-16k:latest"

# llm=ChatOllama(base_url="http://localhost:11434",model=gemma_model)
llm = ChatOpenAI(base_url="https://openrouter.ai/api/v1",model="upstage/solar-mini-4-5", temperature=0)

html_agent_llm = ChatOpenAI(base_url="https://openrouter.ai/api/v1",model="upstage/solar-mini-4-5", temperature=1)
