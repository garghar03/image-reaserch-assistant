import os
import base64
import mimetypes
from pathlib import Path
from langsmith import traceable
import mcp
from mcp.server.fastmcp import FastMCP, Context
from google import genai
from google.genai import types
from dotenv import load_dotenv
import logging

load_dotenv()

mcp = FastMCP("VisualAnalysisServer")
GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")


@traceable(name="load_image_from_path")
@mcp.tool()
def load_image_from_path(image_path: str, ctx: Context) -> dict:
    """
    Loads an image from a server-accessible file path, encodes it to Base64,
    and determines its MIME type.

    Args:
        image_path: The absolute path to the image file, which must be
                   accessible by the server running this tool.
    Returns:
        A dictionary containing the 'base64_image_string' and 'mime_type',
        or an 'error' key if loading fails.
    """
    try:
        image_path = Path(image_path)
        if not image_path.is_file():
            ctx.error(
                f"The file '{image_path}' does not exist. Please provide a valid image file path."
            )
            return {
                "error": f"The file '{image_path}' does not exist. Please provide a valid image file path."
            }

        with open(image_path, "rb") as image_file:
            ctx.info(
                f"Successfully loaded image from '{image_path}'. Encoding to Base64..."
            )
            image_bytes = image_file.read()

            base64_image_string = base64.b64encode(image_bytes).decode("utf-8")
            ctx.info(f"Image successfully encoded to Base64. Determining MIME type...")
            mime_type, _ = mimetypes.guess_type(image_path)
            if not mime_type:
                mime_type = "application/octet-stream"  # A generic default
                ctx.info(
                    f"Could not determine MIME type for '{image_path}'. Using default: {mime_type}"
                )

            return {"base64_image_string": base64_image_string, "mime_type": mime_type}
    except FileNotFoundError:
        ctx.error(
            f"The file '{image_path}' was not found. Please check the path and try again."
        )
        return {
            "error": f"The file '{image_path}' was not found. Please check the path and try again."
        }
    except Exception as e:
        ctx.error(f"An error occurred while loading the image: {e}")
        return {"error": f"An error occurred while loading the image: {e}"}


@mcp.tool()
@traceable(name="get_image_description")
def get_image_description(
    base64_image_string: str, mime_type: str, ctx: Context
) -> str:
    """
    Performs a deep analysis of a Base64 encoded image and returns a detailed,
    descriptive paragraph about its content. If the image is of a known landmark,
    it will be specifically identified. This description is intended to be used
    as a high-quality search query for a research tool.

    Args:
        base64_image_string: The image file encoded as a Base64 string.
        mime_type: The MIME type of the image (e.g., "image/jpeg", "image/png").

    Returns:
        A single string containing a detailed description of the image.
        Returns an error message if analysis fails.

    """
    try:
        image_bytes = base64.b64decode(base64_image_string)
        ctx.info(f"Image bytes decoded. Analyzing content...")

        image_parts = types.Part.from_bytes(mime_type=mime_type, data=image_bytes)

        # --- prompt text ---
        prompt_text = (
            "Analyze this image in detail. Provide a concise, one-paragraph description. "
            "If it is a famous landmark, work of art, or specific location, identify it by name. "
            "Focus on the most important and defining elements in the image that would be useful for a web search. "
            "For example, instead of 'a building', say 'the Eiffel Tower in Paris'. "
            "Do not add any conversational filler; return only the description."
        )

        model = genai.Client("gemini-2.5-flash", google_api_key=GOOGLE_GEMINI_API_KEY)

        response = model.generate_content([image_parts, prompt_text])
        description = response.text.strip()
        ctx.info(f"Image analysis complete. Description generated.")
        return description

    except Exception as e:
        ctx.error(f"Error decoding Base64 image: {e}")
        return f"Error decoding Base64 image: {e}"


if __name__ == "__main__":
    logging.getLogger("mcp").setLevel(logging.WARNING)
    mcp.run(transport="stdio")
