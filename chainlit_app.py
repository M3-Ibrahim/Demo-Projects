import chainlit as cl
import httpx

API_URL = "http://localhost:8002/chat/stream"


@cl.on_message
async def main(message: cl.Message):

    msg = cl.Message(content="")
    await msg.send()

    try:
        async with httpx.AsyncClient(timeout=None) as client:

            async with client.stream(
                "POST",
                API_URL,
                json={
                    "message": message.content,
                    "output_mode": 0,
                },
            ) as response:

                print("Status:", response.status_code)

                response.raise_for_status()

                async for chunk in response.aiter_text():

                    print(repr(chunk))

                    if chunk.startswith("data:"):
                        token = chunk.replace("data:", "").strip()

                        if token == "[DONE]":
                            break

                        msg.content += token + " "
                        await msg.update()

    except Exception as e:
        msg.content = f"❌ Error: {e}"
        await msg.update()