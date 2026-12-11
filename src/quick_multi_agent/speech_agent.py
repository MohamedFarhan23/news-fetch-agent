
from langchain_core.messages import HumanMessage,ToolMessage,AIMessage,SystemMessage
from langchain.agents import create_agent
from mcp_client import perform_search
from tools import get_current_date_and_time,write_file,do_web_search
from pathlib import Path
from llm_config import llm
current_path=Path(__file__).resolve().parent

tools=[do_web_search,get_current_date_and_time]

system_prompt= SystemMessage(content="""
You are an expert JSON to text assistant.
Your job is to take the JSON string given to you and to analyse it deeply and summarise in around 60 words and respond with a response text that would be used by a text to Speech model to read alout to the user.
Make sure it doesn't include special characters ,short forms and things that text to speech models struggle with.
""")
speech_agent=create_agent(model=llm,tools=tools,system_prompt=system_prompt)

prompt=[system_prompt]

def invoke(message:HumanMessage):
    response=speech_agent.invoke({'messages':[system_prompt,message]})
    return response
