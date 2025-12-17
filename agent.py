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

# Ensure project name is set for LangSmith
os.environ.setdefault("LANGSMITH_PROJECT", "llmops-demo")

groq_key = os.getenv("GROQ_API_KEY")
if not groq_key:
    raise RuntimeError("GROQ_API_KEY missing in .env")


@st.cache_resource
def get_clients_and_graph():
    # ----- MCP client -----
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

    # validate servers once
    _ = asyncio.run(_load_tools())

    # ----- LLM + graph (LLM-only) -----
    base_llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        groq_api_key=groq_key,
    )
    llm = base_llm

    builder = StateGraph(MessagesState)
    builder.add_node("llm", lambda state: {"messages": llm.invoke(state["messages"])})
    builder.add_edge(START, "llm")
    builder.add_edge("llm", END)
    graph = builder.compile()

    return client, graph


mcp_client, graph = get_clients_and_graph()

SYSTEM_PROMPT = """
You are a concise assistant that sometimes receives extra context about
weather or company docs inside the user message. Use that context
verbatim when it is present. Answer in one or two sentences. For casual greetings
like "hi" or "hello", respond naturally.
"""


async def build_augmented_query(user_query: str) -> str:
    """Decide which MCP tools to call and build a new query for the LLM."""
    text = user_query.lower()

    # 1) Weather questions
    if "weather" in text or "temperature" in text:
        # simple location extraction
        location = "Delhi"
        for kw in ["weather in", "temperature in"]:
            if kw in text:
                idx = text.index(kw) + len(kw)
                loc_raw = user_query[idx:].strip()
                for sep in ["?", ".", ",", " and "]:
                    if sep in loc_raw:
                        loc_raw = loc_raw.split(sep)[0]
                        break
                location = loc_raw.strip() or "Delhi"
                break

        async with mcp_client.session("weather") as session:
            res = await session.call_tool("get_weather", {"location": location})

        # FastMCP gives dict-like JSON in structuredContent or as text
        if res.structuredContent:
            data = res.structuredContent
        else:
            # fallback: plain text
            data = {"raw": res.content[0].text}  # type: ignore[attr-defined]

        ctx = f"[WEATHER_CONTEXT] {data}"
        return f"{ctx}\n\nUser question: {user_query}"

    if any(kw in text for kw in ["company", "faq", "project", "code sample", "mcp"]):
        async with mcp_client.session("docs") as session:
            files_res = await session.call_tool("list_files", {})
            # structuredContent is {'result': [list_of_files]}
            if files_res.structuredContent:
                files = files_res.structuredContent["result"]
            else:
                # fallback: plain text, one filename per line
                raw = files_res.content[0].text  # type: ignore[attr-defined]
                files = [line.strip() for line in raw.splitlines() if line.strip()]

            print("FILES:", files, flush=True)

            parts = []
            for fname in files:
                doc_res = await session.call_tool("read_file", {"filename": fname})
                if doc_res.structuredContent:
                    doc_text = doc_res.structuredContent
                else:
                    doc_text = doc_res.content[0].text  # type: ignore[attr-defined]
                parts.append(f"--- {fname} ---\n{doc_text}")

        docs_ctx = "\n\n".join(parts)
        ctx = f"[DOCS_CONTEXT]\n{docs_ctx}"
        return f"{ctx}\n\nUser question: {user_query}"

    else:
        return user_query


def run_agent(query: str) -> str:
    # decide + call MCP tools if needed
    augmented_query = asyncio.run(build_augmented_query(query))
    print("AUGMENTED QUERY:\n", augmented_query, flush=True)

    result = asyncio.run(
        graph.ainvoke(
            {
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": augmented_query},
                ]
            }
        )
    )
    last_message = result["messages"][-1]
    return last_message.content
