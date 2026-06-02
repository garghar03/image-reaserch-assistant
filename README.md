# Image Research Assistant

An intelligent multi-tool AI assistant that combines image analysis with web research to provide comprehensive answers to user queries. Built with [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) servers, LangGraph agents, and Google Gemini.

## Features

- 🖼️ **Image Analysis** – Upload images and get detailed descriptions powered by Google Gemini's vision capabilities
- 📚 **Wikipedia Research** – Automatically fetch relevant information from Wikipedia to complement image analysis
- 🔗 **Intelligent Tool Chaining** – LangGraph-powered agent intelligently sequences image analysis and research tool calls
- 🎨 **Interactive Web UI** – Clean, modern Gradio interface for uploading images and asking questions
- 🔌 **MCP Server Architecture** – Modular, extensible design using Model Context Protocol for tool management

## How It Works

1. **Upload an Image** – Select an image file and ask a question about it
2. **Image Analysis** – The vision server analyzes the image and generates a detailed description
3. **Smart Chaining** – The LLM agent decides if additional research is needed
4. **Wikipedia Lookup** – If necessary, the research server fetches relevant information
5. **Unified Response** – The agent combines insights from all tools into a comprehensive answer

## Tech Stack

- **LLM**: Google Gemini 2.5 Flash
- **Agent Framework**: LangGraph
- **Tool Protocol**: Model Context Protocol (MCP)
- **Web UI**: Gradio
- **Language**: Python 3.12+

## Prerequisites

- **Python 3.12+** – [Download here](https://www.python.org/downloads/)
- **Google Gemini API Key** – [Free API key](https://ai.google.dev/)
- **Git** – [Download here](https://git-scm.com/)

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/garghar03/image-research-assistant.git
cd image-research-assistant
```

### 2. Create a Virtual Environment

**On Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**On macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Copy the example environment file and add your API keys:

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
GOOGLE_GEMINI_API_KEY=your-api-key-here
LANGSMITH_TRACING=false
```

**Get a Google Gemini API Key:**
1. Go to [Google AI Studio](https://ai.google.dev/)
2. Click "Create API Key"
3. Copy the key and paste it into `.env`

### 5. Run the Application

```bash
python mcp_client.py
```

The Gradio web UI will launch at `http://localhost:7860`

## Project Structure

```
Image-research-assistant/
├── mcp_client.py                    # Main entry point – LangGraph agent & Gradio UI
├── visual_analysis_server.py        # MCP server for image analysis (Gemini)
├── wikipedia_research_server.py     # MCP server for Wikipedia research
├── requirements.txt                 # Python dependencies
├── .env.example                     # Template for environment variables
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

## MCP Servers

### Visual Analysis Server
Provides image understanding capabilities:
- **`load_image_from_path`** – Loads images and encodes them to Base64
- **`get_image_description`** – Generates detailed, searchable descriptions using Gemini

### Wikipedia Research Server
Provides knowledge retrieval capabilities:
- **`search_wikipedia`** – Searches Wikipedia for relevant articles
- **`get_wikipedia_summary`** – Fetches detailed article summaries

## Usage Examples

### Example 1: Analyze a Landmark
1. Upload an image of the Eiffel Tower
2. Ask: "What is this landmark and why is it famous?"
3. The assistant will:
   - Analyze the image and identify it as the Eiffel Tower
   - Research its history, construction, and cultural significance
   - Provide a comprehensive answer

### Example 2: General Research
1. Leave the image box empty
2. Ask: "Tell me about climate change"
3. The assistant will fetch relevant Wikipedia information and provide an answer

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'mcp'"
**Solution:** Make sure you're using the virtual environment:
```bash
# Windows
.\.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

### Issue: "GOOGLE_GEMINI_API_KEY not found"
**Solution:** Verify your `.env` file exists and contains the API key. The file should match `.env.example` structure.

### Issue: "Connection closed" when running the app
**Solution:** Ensure both MCP servers (visual analysis and Wikipedia) can start. Try running them individually:
```bash
python visual_analysis_server.py
python wikipedia_research_server.py
```

### Issue: Gradio interface won't launch
**Solution:** Check if port 7860 is in use. Gradio will automatically use the next available port (7861, 7862, etc.).

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_GEMINI_API_KEY` | ✅ Yes | API key from [Google AI Studio](https://ai.google.dev/) |
| `LANGSMITH_TRACING` | ❌ No | Enable LangSmith tracing (default: false) |
| `LANGSMITH_API_KEY` | ❌ No | LangSmith API key for tracing |
| `LANGSMITH_ENDPOINT` | ❌ No | LangSmith endpoint URL |
| `LANGSMITH_PROJECT` | ❌ No | LangSmith project name |

## Future Enhancements

- 🎯 Support for additional image analysis models
- 🔄 Multi-image comparison capabilities  
- 📖 Integration with additional knowledge sources (Google Search, Arxiv, etc.)
- 💾 Conversation history persistence with SQLite/PostgreSQL
- 🎨 Custom research templates and workflows
- 🌐 API server mode for programmatic access
- 🔐 User authentication and multi-tenant support

## Development

### Running in Development Mode

```bash
# With debug output
LANGSMITH_TRACING=true python mcp_client.py
```

### Adding a New MCP Server

1. Create a new Python file (e.g., `custom_server.py`)
2. Use FastMCP to define tools:
```python
from mcp.server.fastmcp import FastMCP

server = FastMCP("CustomServer")

@server.tool()
def my_tool(input_param: str) -> str:
    """Tool description"""
    return f"Result: {input_param}"

if __name__ == "__main__":
    server.run(transport="stdio")
```
3. Register in `mcp_client.py`:
```python
server_configs = {
    "custom": {
        "command": "python",
        "args": ["custom_server.py"],
        "transport": "stdio",
    },
}
```

## Security

- **Never commit `.env` files** – Use `.env.example` as a template only
- **Rotate API keys regularly** – If you accidentally expose keys, revoke them immediately
- **Use environment variables** – Never hardcode secrets in source code
- **Review dependencies** – Run `pip audit` to check for vulnerable packages

```bash
pip install pip-audit
pip-audit
```

## License

MIT License – See LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests.

## Support

- 🐛 **Report Bugs** – Open an issue on GitHub
- 💡 **Request Features** – Start a discussion on GitHub
- 📞 **Get Help** – Check existing issues or create a new one

## Resources

- [Model Context Protocol Documentation](https://modelcontextprotocol.io/)
- [Google Gemini API Documentation](https://ai.google.dev/docs)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [Gradio Documentation](https://www.gradio.app/)

---

**Made with ❤️ by the AI transition team**
