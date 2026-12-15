from langchain_core.messages import HumanMessage,ToolMessage,AIMessage,SystemMessage
from pathlib import Path
import json
from dotenv import load_dotenv
_= load_dotenv()
import news_agent
import html_drafter_agent
import speech_agent
from stt import start_recording
from tts import text_to_speech
from news_validation import validate_news_json

current_path=Path(__file__).resolve().parent

# query= input(str("Enter your news query?"))

print("starting to record")
audio_text=start_recording()
print(audio_text)
# human_message=HumanMessage("What are the top news in Tamilnadu today?")
human_message=HumanMessage(audio_text)

news_agent_response=news_agent.invoke(human_message)
structured_response_json=news_agent_response["structured_response"].model_dump_json(indent=2)
# validate_news_json(structured_response_json)
# print(f"in json format, {structured_response_json.model_dump_json(indent=2)}")
response_text_obj=news_agent_response['messages'][-1]

response_text_obj.pretty_print()

try:
    speech_agent_res=speech_agent.invoke(structured_response_json)['messages'][-1]
    speech_agent_res.pretty_print()
    text_to_speech(speech_agent_res.text)
except KeyboardInterrupt:
    pass

html_drafter_agent_response= html_drafter_agent.invoke(structured_response_json)
html_drafter_agent_response['messages'][-1].pretty_print()
