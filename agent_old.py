# # from dotenv import load_dotenv
# # from langgraph.constants import START, END
# # import os
# # import asyncio
# # import streamlit as st

# # from langchain_groq import ChatGroq
# # from langchain_mcp_adapters.client import MultiServerMCPClient
# # from langchain_mcp_adapters.tools import load_mcp_tools
# # from langgraph.graph import StateGraph, MessagesState
# # from langgraph.prebuilt import ToolNode, tools_condition

# # load_dotenv()

# # groq_key = os.getenv("GROQ_API_KEY")
# # if not groq_key:
# #     raise RuntimeError("GROQ_API_KEY missing in .env")

# # @st.cache_resource
# # def get_graph():
# #     env_api = os.getenv("API_KEY", "")
# #     client = MultiServerMCPClient(
# #         {
# #             "weather": {
# #                 "transport": "stdio",
# #                 "command": "python",
# #                 "args": ["mcp_servers/weather_mcp_server.py"],
# #                 "env": {"API_KEY": env_api},
# #             },
# #             "docs": {
# #                 "transport": "stdio",
# #                 "command": "python",
# #                 "args": ["mcp_servers/docs_mcp_server.py"],
# #             },
# #         }
# #     )

# #     async def _load_tools():
# #         tools = []
# #         async with client.session("weather") as session:
# #             tools.extend(await load_mcp_tools(session))
# #         async with client.session("docs") as session:
# #             tools.extend(await load_mcp_tools(session))
# #         return tools

# #     tools = asyncio.run(_load_tools())
# #     # tools loaded, but NOT passed via bind_tools

# #     base_llm = ChatGroq(
# #         model="llama-3.3-70b-versatile",
# #         groq_api_key=os.getenv("GROQ_API_KEY"),
# #     )
# #     llm = base_llm  # no bind_tools

# #     builder = StateGraph(MessagesState)
# #     builder.add_node("llm", lambda state: {"messages": llm.invoke(state["messages"])})
# #     builder.add_edge(START, "llm")
# #     builder.add_edge("llm", END)

# #     return builder.compile()


# # graph = get_graph()

# # SYSTEM_PROMPT = """
# # You are a helpful assistant with access to tools.

# # 1. If the user asks anything about company information, FAQs, project details, or code samples,
# #    first use the `docs` tools (`list_files`, `read_file`) to look for an exact or partial answer
# #    in the docs folder, then answer using that content.
# # 2. If the user asks about weather, always use the `get_weather` tool.
# # 3. For all other questions, answer directly using your own knowledge.
# # 4. Always respond to the user in natural language, not in tool-call format.
# # """

# # SYSTEM_PROMPT = """
# # You are a helpful assistant with access to external tools (weather and docs).
# # The router node may sometimes answer directly using those tools.
# # If the latest assistant message already contains a concrete answer, do not repeat it;
# # instead, elaborate or clarify if the user asks a follow-up question.
# # """

# # # --- public entrypoint (used by Streamlit) ---
# # def run_agent(query: str) -> str:
# #     result = asyncio.run(
# #         graph.ainvoke(
# #             {
# #                 "messages": [
# #                     {"role": "system", "content": SYSTEM_PROMPT},
# #                     {"role": "user", "content": query},
# #                 ]
# #             }
# #         )
# #     )
# #     last_message = result["messages"][-1]
# #     return last_message.content




# from dotenv import load_dotenv
# from langgraph.constants import START, END
# import os
# import asyncio
# import json
# import streamlit as st

# from langchain_groq import ChatGroq
# from langchain_mcp_adapters.client import MultiServerMCPClient
# from langchain_mcp_adapters.tools import load_mcp_tools
# from langgraph.graph import StateGraph, MessagesState
# from langchain_core.messages import AIMessage, BaseMessage

# load_dotenv()

# groq_key = os.getenv("GROQ_API_KEY")
# if not groq_key:
#     raise RuntimeError("GROQ_API_KEY missing in .env")


# @st.cache_resource
# def get_graph():
#     env_api = os.getenv("API_KEY", "")
#     client = MultiServerMCPClient(
#         {
#             "weather": {
#                 "transport": "stdio",
#                 "command": "python",
#                 "args": ["mcp_servers/weather_mcp_server.py"],
#                 "env": {"API_KEY": env_api},
#             },
#             "docs": {
#                 "transport": "stdio",
#                 "command": "python",
#                 "args": ["mcp_servers/docs_mcp_server.py"],
#             },
#         }
#     )

#     async def _load_tools():
#         tools = []
#         async with client.session("weather") as session:
#             tools.extend(await load_mcp_tools(session))
#         async with client.session("docs") as session:
#             tools.extend(await load_mcp_tools(session))
#         return tools

#     _ = asyncio.run(_load_tools())  # just validate servers

#     base_llm = ChatGroq(
#         model="llama-3.3-70b-versatile",
#         groq_api_key=groq_key,
#     )
#     llm = base_llm

#     # ----- router node -----
#     async def router(state: MessagesState) -> MessagesState:
#         messages: list[BaseMessage] = state["messages"]
#         user_msg = messages[-1].content
#         text = user_msg.lower()

#         # Weather question → use MCP
#         if "weather" in text or "temperature" in text:
#             # very simple location extraction
#             location = user_msg
#             for kw in ["weather in", "temperature in", "in "]:
#                 if kw in text:
#                     idx = text.rfind(kw)
#                     location = user_msg[idx + len(kw):].strip().rstrip("?")
#                     break
#             if not location:
#                 location = "Delhi"

#             async with client.session("weather") as session:
#                 call_res = await session.call_tool(
#                     "get_weather",
#                     {"location": location},
#                 )

#             print("call_res =", call_res, flush=True)

#             # FastMCP returns JSON as text in first content block
#             # text_out = call_res.content[0].text  # type: ignore[attr-defined]
#             # data = json.loads(text_out)
#             first_block = call_res.content[0]
#             text_out = getattr(first_block, "text", None)
#             if text_out:
#                 # text_out is already something like:
#                 # "location=Delhi, temp_c=23.5, description=clear sky"
#                 answer = f"Weather tool says: {text_out}"
#             else:
#                 answer = f"Weather tool returned: {first_block}"

#             # data = call_res.result
#             # answer = (
#             #     f"In {data['location']}, it is {data['temp_c']}°C "
#             #     f"with {data['description']}."
#             # )
#             messages.append(AIMessage(content=answer))
#             return {"messages": messages}

#         # For now, other questions go straight to LLM
#         return {"messages": messages}

#     # ----- graph wiring -----
#     builder = StateGraph(MessagesState)
#     # router can short-circuit to END by adding a flag
#     async def router(state: MessagesState) -> MessagesState:
#         messages: list[BaseMessage] = state["messages"]
#         user_msg = messages[-1].content
#         text = user_msg.lower()

#         if "weather" in text or "temperature" in text:
#             # ... your existing weather logic ...
#             messages.append(AIMessage(content=answer))
#             # mark that we already answered
#             return {"messages": messages, "done": True}

#         return {"messages": messages, "done": False}

#     # use extended state with a 'done' flag
#     class RouterState(MessagesState):
#         done: bool = False

#     builder = StateGraph(RouterState)
#     builder.add_node("router", router)
#     builder.add_node("llm", lambda state: {"messages": llm.invoke(state["messages"])})

#     # START -> router
#     builder.add_edge(START, "router")

#     # conditional edge: if router set done=True, go to END, else go to llm
#     def route_after_router(state: RouterState):
#         return "__end__" if state.get("done") else "llm"

#     builder.add_conditional_edges(
#         "router",
#         route_after_router,
#         {"llm": "llm", "__end__": END},
#     )

#     builder.add_edge("llm", END)

#     return builder.compile()


# graph = get_graph()

# SYSTEM_PROMPT = """
# You are a concise assistant. If the previous assistant message already
# contains a concrete answer (for example, the weather sentence), only add
# follow-up clarification or extra detail when the user asks for it.
# """

# def run_agent(query: str) -> str:
#     result = asyncio.run(
#         graph.ainvoke(
#             {
#                 "messages": [
#                     {"role": "system", "content": SYSTEM_PROMPT},
#                     {"role": "user", "content": query},
#                 ]
#             }
#         )
#     )
#     last_message = result["messages"][-1]
#     return last_message.content




from dotenv import load_dotenv
from langgraph.constants import START, END
import os
import asyncio
import streamlit as st

from langchain_groq import ChatGroq
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.graph import StateGraph, MessagesState

load_dotenv()

groq_key = os.getenv("GROQ_API_KEY")
if not groq_key:
    raise RuntimeError("GROQ_API_KEY missing in .env")


@st.cache_resource
def get_graph():
    env_api = os.getenv("API_KEY", "")
    client = MultiServerMCPClient(
        {
            "weather": {
                "transport": "stdio",
                "command": "python",
                "args": ["mcp_servers/weather_mcp_server.py"],
                "env": {"API_KEY": env_api},
            },
            "docs": {
                "transport": "stdio",
                "command": "python",
                "args": ["mcp_servers/docs_mcp_server.py"],
            },
        }
    )

    async def _load_tools():
        tools = []
        async with client.session("weather") as session:
            tools.extend(await load_mcp_tools(session))
        async with client.session("docs") as session:
            tools.extend(await load_mcp_tools(session))
        return tools

    _ = asyncio.run(_load_tools())  # just validate servers

    base_llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        groq_api_key=groq_key,
    )
    llm = base_llm

    builder = StateGraph(MessagesState)
    builder.add_node("llm", lambda state: {"messages": llm.invoke(state["messages"])})
    builder.add_edge(START, "llm")
    builder.add_edge("llm", END)

    return builder.compile()


graph = get_graph()

SYSTEM_PROMPT = """
You are a helpful assistant with access to tools.

1. If the user asks anything about company information, FAQs, project details, or code samples,
   first use the `docs` tools (`list_files`, `read_file`) to look for an exact or partial answer
   in the docs folder, then answer using that content.
2. If the user asks about weather, always use the `get_weather` tool.
3. For all other questions, answer directly using your own knowledge base that you trained on.
4. Always respond to the user in natural language, not in tool-call format.
5. Look the question carefully and answer concisely.
"""

def run_agent(query: str) -> str:
    result = asyncio.run(
        graph.ainvoke(
            {
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": query},
                ]
            }
        )
    )
    last_message = result["messages"][-1]
    return last_message.content
