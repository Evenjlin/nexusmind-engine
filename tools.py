import os 
from dotenv import load_dotenv
from langchain.tools import tool 
import requests
from bs4 import BeautifulSoup
from langchain_community.tools import DuckDuckGoSearchRun
from rich import print

# Load environment keys
load_dotenv()

# Initialize the free DuckDuckGo Search Tool
ddg_search = DuckDuckGoSearchRun()

@tool
def web_search(query: str) -> str:
    """Search the web for recent and reliable information on a topic. Returns text snippets."""
    try:
        # Executes search using DuckDuckGo directly
        return ddg_search.run(query)
    except Exception as e:
        return f"Search failed due to network error: {str(e)}"


@tool
def scrape_url(url: str) -> str:
    """Scrape and return clean text content from a given URL for deeper reading."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        resp = requests.get(url, timeout=10, headers=headers)
        
        if resp.status_code != 200:
            return f"Failed to retrieve page. Status code: {resp.status_code}"
            
        soup = BeautifulSoup(resp.text, "html.parser")
        
        # Clean out non-content HTML structures
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
            
        # Extract clean text context up to 5000 characters
        return soup.get_text(separator=" ", strip=True)[:5000]
        
    except Exception as e:
        return f"Could not scrape URL due to error: {str(e)}"


# --- Local Test Block ---
if __name__ == "__main__":
    print("[bold green]Testing Your Brand New DuckDuckGo Tools...[/bold green]\n")
    
    # 1. Test Web Search
    print("[blue]Testing Web Search with query: 'AI developments 2026'[/blue]")
    search_res = web_search.invoke({"query": "AI developments 2026"})
    print(search_res[:800] + "\n...[truncated]")
    
    # 2. Test Scraping
    print("\n[blue]Testing Scraper with URL: 'https://en.wikipedia.org/wiki/Artificial_intelligence'[/blue]")
    scrape_res = scrape_url.invoke({"url": "https://en.wikipedia.org/wiki/Artificial_intelligence"})
    print(scrape_res[:500] + "\n...[truncated]")