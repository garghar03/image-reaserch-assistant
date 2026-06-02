import asyncio
import gradio as gr
from mcp import StdioServerParameters
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import AnyMessage, add_messages
from langgraph.checkpoint.memory import MemorySaver
from typing import Annotated, List
from typing_extensions import TypedDict
from langsmith import traceable
from dotenv import load_dotenv
import os

load_dotenv()  # Load environment variables from .env file

# Ensure compatibility: some langchain_core versions expect `langchain.verbose`
# to exist on the top-level `langchain` module. Provide a safe default if
# the attribute is missing to avoid AttributeError during model init.
import langchain as _langchain

if not hasattr(_langchain, "verbose"):
    setattr(_langchain, "verbose", False)
if not hasattr(_langchain, "debug"):
    setattr(_langchain, "debug", False)
# Some langchain_core versions expect `langchain.llm_cache` to exist.
# Provide a safe default (None) so `get_llm_cache()` can handle it.
if not hasattr(_langchain, "llm_cache"):
    setattr(_langchain, "llm_cache", None)

# Heavy langchain/langgraph imports are deferred into `create_graph`
# to avoid importing large deps (transformers, etc.) at module import time.

# Import the MultiServerMCPClient
from langchain_mcp_adapters.client import MultiServerMCPClient

server_configs = {
    "wikipedia": {
        "command": "python",
        "args": ["wikipedia_research_server.py"],
        "transport": "stdio",
    },
    "vision": {
        "command": "python",
        "args": ["visual_analysis_server.py"],
        "transport": "stdio",
    },
}


class State(TypedDict):
    messages: Annotated[List[AnyMessage], add_messages]


@traceable(name="create_graph")
def create_graph(tools: list):
    # Defer heavy imports to runtime (avoids importing transformers at module import)
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langgraph.prebuilt import tools_condition, ToolNode

    # LLM configuration
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
        google_api_key=os.getenv("GOOGLE_GEMINI_API_KEY"),
    )
    llm_with_tools = llm.bind_tools(tools)

    # --- Updated system prompt to reflect new capabilities ---
    prompt_template = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are an expert research assistant. Your purpose is to provide comprehensive answers to user requests. "
                "You have access to a specialized set of tools for analyzing the content of images and another set for researching topics on Wikipedia. "
                "Intelligently chain these tools together to fulfill the user's request. For example, if a user asks about an image, first analyze the image to understand what it is, then use that understanding to perform research.",
            ),
            MessagesPlaceholder("messages"),
        ]
    )

    chat_llm = prompt_template | llm_with_tools

    # Define chat node (remains the same)
    def chat_node(state: State) -> State:
        response = chat_llm.invoke({"messages": state["messages"]})
        return {"messages": [response]}

    # Build LangGraph with tool routing (remains the same)
    graph = StateGraph(State)
    graph.add_node("chat_node", chat_node)
    graph.add_node("tool_node", ToolNode(tools=tools))
    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges(
        "chat_node", tools_condition, {"tools": "tool_node", "__end__": END}
    )
    graph.add_edge("tool_node", "chat_node")

    return graph.compile(checkpointer=MemorySaver())


async def main():
    # As per the error message, instantiate the client directly
    # The client will manage the server subprocesses internally
    client = MultiServerMCPClient(server_configs)

    # Get a single, unified list of tools from all connected servers
    all_tools = await client.get_tools()

    # Create the LangGraph agent with the aggregated list of tools
    agent = create_graph(all_tools)

    print("The Image Research Assistant is ready and launching on a web UI.")

    # --- Gradio UI Implementation ---
    with gr.Blocks(theme=gr.themes.Default(primary_hue="blue")) as demo:
        gr.Markdown("# Image Research Assistant")
        chatbot = gr.Chatbot(label="Conversation", height=500)

        with gr.Row():
            # The gr.Image component will handle the upload
            # Setting type="filepath" is crucial, as it gives our tool a path to work with
            image_box = gr.Image(type="filepath", label="Upload an Image")

            # The textbox is for the user's text query
            text_box = gr.Textbox(
                label="Ask a question about the image or a general research question.",
                scale=2,  # Makes the textbox wider than the image box
            )

        submit_btn = gr.Button("Submit", variant="primary")

        # This function handles the agent's response
        # It now accepts an image_path from the gr.Image component
        async def get_agent_response(user_text, image_path, chat_history):
            # Normalize incoming chat history to a list of role/content dicts so
            # it is compatible with newer Gradio message format expectations.
            normalized = []
            if chat_history:
                for item in chat_history:
                    # Already in dict format
                    if isinstance(item, dict) and "role" in item and "content" in item:
                        normalized.append(item)
                        continue
                    # Old tuple format (user, bot)
                    if isinstance(item, (list, tuple)) and len(item) == 2:
                        user_item, bot_item = item
                        if user_item is not None:
                            normalized.append(
                                {"role": "user", "content": str(user_item)}
                            )
                        if bot_item is not None:
                            normalized.append(
                                {"role": "assistant", "content": str(bot_item)}
                            )

            # Build the message the agent will receive
            if image_path:
                full_message = f"{user_text} {image_path}"
            else:
                full_message = user_text

            # Append the user's message to the normalized history for UI immediacy
            normalized.append({"role": "user", "content": full_message})

            # Call the agent
            response = await agent.ainvoke(
                {"messages": [("user", full_message)]},
                config={"configurable": {"thread_id": "gradio-session"}},
            )

            # Extract assistant reply and append
            bot_message = response["messages"][-1].content
            normalized.append({"role": "assistant", "content": bot_message})

            # Return updated values: clear textbox, updated chat history, clear image box
            return ("", normalized, None)

        # Wire up the submit button to the handler function
        submit_btn.click(
            get_agent_response,
            [text_box, image_box, chatbot],
            [text_box, chatbot, image_box],
        )

    # Launch the Gradio web server
    demo.launch(server_name="0.0.0.0", share=True)


if __name__ == "__main__":
    asyncio.run(main())
