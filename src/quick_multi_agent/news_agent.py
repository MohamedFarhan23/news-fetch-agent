from news_validation import NewsItem, NewsResponse
from langchain_core.messages import HumanMessage,ToolMessage,AIMessage,SystemMessage
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from mcp_client import perform_search
from tools import get_current_date_and_time,write_file,do_web_search
from pathlib import Path
from llm_config import llm
current_path=Path(__file__).resolve().parent


tools=[do_web_search,get_current_date_and_time]

system_prompt= SystemMessage(content="""
You are an news assistant.Your job is to give the relevant news based on the users topic.
Make sure you know the exact date and time by using tool if the user says something relative like "today", "yesterday" and so on.
To get the latest and authentic news, use the web search tool and with the precise search input based on the user query and the date, time context.
Each news can be under 100 words. Don't ever give wrong news.Don't give outdated news as well unless the user asks for it.
You should return only 5 news on the given topic.
""")

# """
#
#Every news must have a date,title,content and the url from which the news is taken.
# The structure that you should be returning should be in JSON with an array of 5 news elements.Make sure you don't repeat the same news twice
# {
#     [
#         {
#         "date":{date},
#         "title:{title},
#         "content":{content},
#         "link":{link}
#         }
#     ]
# }
# The response should only be in JSON object and nothing else.
# """
# human_prompt=HumanMessage(content="News today in Marthandam")

news_agent=create_agent(
    model=llm,
    tools=tools,
    system_prompt=system_prompt,
    response_format=ToolStrategy(NewsResponse)

)
prompt=[system_prompt]

def invoke(message:HumanMessage):
    response=news_agent.invoke({'messages':[system_prompt,message]})
    return response
