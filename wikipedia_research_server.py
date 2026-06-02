from typing import Any, Dict, List
import mcp
from mcp.server.fastmcp import FastMCP, Context
import wikipedia
from langsmith import traceable

mcp = FastMCP("WikipediaResearchServer")


@traceable(name="fetch_wikipedia_summary")
@mcp.tool()
def fetch_wikipedia_summary(
    topic: str, ctx: Context, num_articles: int = 1
) -> List[Dict[str, Any]]:
    """
    Searches Wikipedia for a given query and returns the title, URL, and a brief
    summary for the top matching articles.

    Args:
        query: The search term or topic to look up (e.g., "Eiffel Tower").
        num_articles: The number of top articles to return. Defaults to 1.

    Returns:
        A list of dictionaries, where each dictionary contains the 'title',
        'summary', and 'url' of an article. Returns a list with an error
        dictionary if something goes wrong.
    """
    ctx.info(f"Received request to fetch Wikipedia summary for topic: '{topic}'")
    try:
        search_results = wikipedia.search(topic, results=num_articles)
        ctx.info(f"Found {len(search_results)} articles for topic '{topic}'")

        if not search_results:
            ctx.warning(f"No articles found for topic '{topic}'")
            return [{"error": f"No articles found for topic '{topic}'"}]

        articles_info = []
        for title in search_results:
            try:
                page = wikipedia.page(title)

                url = page.url
                articles_info.append(
                    {"title": title, "summary": page.summary.split("\n")[0], "url": url}
                )
                ctx.debug(f"Fetched article: '{title}' with URL: {url}")
            except wikipedia.DisambiguationError as e:
                ctx.warning(
                    f"Disambiguation error for '{title}': {e}. Skipping this article."
                )
                continue
            except wikipedia.PageError as e:
                ctx.warning(f"Page error for '{title}': {e}. Skipping this article.")
                continue
            except Exception as e:
                ctx.error(f"Unexpected error fetching article '{title}': {e}")

        return articles_info

    except Exception as e:
        ctx.error(f"An error occurred while fetching Wikipedia summary: {e}")
        return [{"error": f"An error occurred: {e}"}]


if __name__ == "__main__":
    mcp.run(transport="stdio")
