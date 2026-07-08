from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.responses import StreamingResponse

from langchain_core.messages import HumanMessage, AIMessage

from graph import app as graph_app

app = FastAPI()


class ChatRequest(BaseModel):
    message: str
    output_mode: int = 0


# -----------------------------
# GLOBAL CHAT HISTORY
# -----------------------------
chat_history = []


def stream_generator(message: str, output_mode: int):

    global chat_history

    # Add user message
    chat_history.append(HumanMessage(content=message))

    state = {
        "messages": chat_history,
        "output_mode": output_mode,
    }

    result = graph_app.invoke(state)

    response = result["messages"][-1].content

    # Save assistant message back into history
    chat_history.append(AIMessage(content=response))

    # Streaming simulation
    for chunk in response.split():
        yield f"data: {chunk}\n\n"


@app.post("/chat/stream")
def chat_stream(req: ChatRequest):

    return StreamingResponse(
        stream_generator(req.message, req.output_mode),
        media_type="text/event-stream",
    )