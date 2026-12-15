from langchain.tools import tool
from datetime import datetime
from mcp_client import perform_search
from pathlib import Path

@tool
def get_current_date_and_time():
    """
    This function is used to get the current date and time of the user
    """
    return datetime.now().isoformat()

@tool
def write_file(text:str,file_name:str):
    """
    Given content and file_name, it writes it in a persistent file in the users directory
    """
    try:
        current_path=Path(__file__).resolve().parent.parent.parent
        with open(current_path/"news"/file_name,'w',encoding="utf-8") as f:
            f.write(text)
        print('written')
        return "File write successfull"
    except Exception as e:
        return f"Exception raise during file write , {e}"


@tool
def do_web_search(query=""):
    """This function is used to search on the web"""
    return perform_search(query=query)
