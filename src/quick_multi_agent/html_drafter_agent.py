from langchain_core.messages import HumanMessage,ToolMessage,AIMessage,SystemMessage
from langchain.agents import create_agent
from mcp_client import perform_search
from tools import get_current_date_and_time,write_file,do_web_search
from pathlib import Path
from llm_config import html_agent_llm

current_path=Path(__file__).resolve().parent


# llm=ChatOllama(base_url="http://localhost:11434",model=gemma_model)

html_drafter_system_prompt="""
You are an html drafting assistant. Your job is to take the input given to you and put those into visually applealing HTML code to write it in a file.
The UI should be modern with the right choice of colors.Use the write_file tool to send the html content into the users file along with the "{file_name.html}" which will be then written to the users system.
The file name should be in the format news_date_time.html
For eg:
    news_11_dec_830pm.html
Be creative and make the UI interactive and likeable to the reader.You should respond nothing after writing the content into the file
"""


system_prompt=SystemMessage(content=html_drafter_system_prompt)

html_drafter_agent=create_agent(
        model=html_agent_llm,
        tools=[write_file],
        system_prompt=html_drafter_system_prompt,
)

human_prompt=HumanMessage(content="News today in Marthandam")

def invoke(message:HumanMessage):
    response=html_drafter_agent.invoke({'messages':[system_prompt,message]})
    return response

# html_agent_call_response= html_drafter_agent.invoke({'messages':response['messages'][-1]})
