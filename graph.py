from typing import TypedDict, List, Annotated, Literal

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)

from langchain_ollama import ChatOllama


# -----------------------------
# LLM
# -----------------------------
llm = ChatOllama(
    model="qwen2.5:7b-instruct",   # better than mistral for formatting
    temperature=0.2,
)


# -----------------------------
# STATE
# -----------------------------
class ChatState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    output_mode: Literal[0, 1, 2]  # 0 chat, 1 markdown, 2 json


# -----------------------------
# STRICT SYSTEM PROMPT
# -----------------------------
SYSTEM_PROMPT = """
You are a precise AI assistant.

You MUST follow OUTPUT MODE strictly.

========================
MODE 0 - CHAT
========================
- Natural conversation
- No document formatting
- No JSON

========================
MODE 1 - MARKDOWN
========================
RULES:
- Output ONLY Markdown
- NO introduction text
- NO "Here is"
- NO explanations
- FIRST character must be: # or text or list

FORMAT RULES:
- Proper Markdown structure
- Use headings, lists, spacing
- Clean readable formatting

========================
MODE 2 - JSON
========================
RULES:
- Output ONLY valid JSON
- First character must be {
- No markdown
- No extra text

========================
GLOBAL RULES
========================
- Never mention modes
- Never explain output
- Never add prefixes like "Sure"
"""


# -----------------------------
# ROUTER (SAFE + STABLE)
# -----------------------------
def intent_router(state: ChatState):

    last_user_msg = state["messages"][-1].content

    router_prompt = f"""
Classify the user request.

Return ONLY one word:

chat
markdown
json

Rules:

chat:
- greetings
- questions
- conversation
- "what did I ask"
- follow-ups

markdown:
- write document
- report
- article
- blog
- explanation in structured form
- README

json:
- explicitly asks for JSON
- structured data
- API response
- machine readable format

User message:
{last_user_msg}
"""

    result = llm.invoke([HumanMessage(content=router_prompt)])
    intent = result.content.strip().lower()

    # HARD SAFETY VALIDATION
    if intent not in {"chat", "markdown", "json"}:
        intent = "chat"

    mapping = {
        "chat": 0,
        "markdown": 1,
        "json": 2,
    }

    return {
        "output_mode": mapping[intent]
    }


# -----------------------------
# BUILD SYSTEM MESSAGE
# -----------------------------
def build_system(state: ChatState):

    mode = state["output_mode"]

    mode_text = {
        0: "CHAT MODE",
        1: "MARKDOWN MODE",
        2: "JSON MODE",
    }

    return SystemMessage(
        content=f"""
{SYSTEM_PROMPT}

CURRENT MODE: {mode_text[mode]}
"""
    )


# -----------------------------
# ASSISTANT NODE
# -----------------------------
def assistant_node(state: ChatState):

    system_msg = build_system(state)

    messages = [
        system_msg,
        *state["messages"]
    ]

    response = llm.invoke(messages)

    return {
        "messages": [response],
        "output_mode": state["output_mode"],
    }


# -----------------------------
# GRAPH SETUP
# -----------------------------
graph = StateGraph(ChatState)

graph.add_node("router", intent_router)
graph.add_node("assistant", assistant_node)

graph.set_entry_point("router")

graph.add_edge("router", "assistant")
graph.add_edge("assistant", END)

app = graph.compile()


# -----------------------------
# CHAT HISTORY
# -----------------------------
chat_history: List[BaseMessage] = []


# -----------------------------
# CHAT FUNCTION
# -----------------------------
def chat(user_input: str):

    global chat_history

    chat_history.append(HumanMessage(content=user_input))

    result = app.invoke({
        "messages": chat_history
    })

    response = result["messages"][-1]

    chat_history.append(AIMessage(content=response.content))

    return response.content


# -----------------------------
# RUN LOOP
# -----------------------------
if __name__ == "__main__":

    print("Chat ready. Type 'exit' to stop.\n")

    while True:

        user_input = input("You: ")

        if user_input.lower() in {"exit", "quit"}:
            break

        print("\nAssistant:\n")
        print(chat(user_input))
        print("\n" + "-" * 50)