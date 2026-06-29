import os
import time  # <--- Added for rate-limit pacing
from dotenv import load_dotenv
from rich import print
from rich.markdown import Markdown
from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

# Load environment keys (.env)
load_dotenv()

def run_research_pipeline(topic: str) -> dict:
    state = {}

    # === STEP 1: SEARCH AGENT WORKING ===
    print("\n" + "[bold magenta]" + "="*50 + "[/bold magenta]")
    print("[bold cyan]🕵️‍♂️ Step 1 - Search Agent is finding relevant sources...[/bold cyan]")
    print("[bold magenta]" + "="*50 + "[/bold magenta]")

    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
    })
    
    state["search_results"] = search_result['messages'][-1].content
    print("\n[bold green]🔍 Search Results Extracted:[/bold green]\n", state['search_results'])


    # PAUSE: Give the Gemini Free Quota a moment to reset (5 seconds)
    print("\n[italic dim yellow]⏳ Pacing API requests to prevent rate limits...[/italic dim yellow]")
    time.sleep(5)


    # === STEP 2: READER AGENT WORKING ===
    print("\n" + "[bold magenta]" + "="*50 + "[/bold magenta]")
    print("[bold cyan]📖 Step 2 - Reader Agent is scraping top resources...[/bold cyan]")
    print("[bold magenta]" + "="*50 + "[/bold magenta]")

    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages": [("user",
            f"Review these search results about '{topic}'. "
            f"Find the actual URLs inside it, use your scrape_url tool on them, and return the raw text.\n\n"
            f"Search Results Context:\n{str(state['search_results'])[:2000]}"
        )]
    })

    if isinstance(reader_result, dict) and "messages" in reader_result:
        raw_content = reader_result['messages'][-1].content
    elif hasattr(reader_result, "content"):
        raw_content = reader_result.content
    else:
        raw_content = str(reader_result)

    state['scraped_content'] = raw_content
    print("\n[bold green]📄 Deep Scraped Text Content Summary:[/bold green]\n")
    print(str(state['scraped_content'])[:1200] + "\n... [Truncated for View]")


    # PAUSE: Another 5-second breath before entering the generation chains
    print("\n[italic dim yellow]⏳ Pacing API requests to prevent rate limits...[/italic dim yellow]")
    time.sleep(5)


    # === STEP 3: WRITER CHAIN COMPILATION ===
    print("\n" + "[bold magenta]" + "="*50 + "[/bold magenta]")
    print("[bold cyan]✍ Step 3 - Writer Chain is drafting the report...[/bold cyan]")
    print("[bold magenta]" + "="*50 + "[/bold magenta]")

    research_combined = (
        f"--- LIVE WEB LINKS DISCOVERED ---\n{state['search_results']}\n\n"
        f"--- DETAILED BACKGROUND CONTEXT ---\n{state['scraped_content']}"
    )

    state["report"] = writer_chain.invoke({
        "topic": topic,
        "research": research_combined
    })

    print("\n[bold green]📝 Final Report Draft Generated (Rendered Markdown):[/bold green]\n")
    print(Markdown(state['report']))


    # PAUSE: One final short pause before the critique evaluation runs
    print("\n[italic dim yellow]⏳ Pacing API requests to prevent rate limits...[/italic dim yellow]")
    time.sleep(4)


    # === STEP 4: CRITIC REVIEW ===
    print("\n" + "[bold magenta]" + "="*50 + "[/bold magenta]")
    print("[bold cyan]🧐 Step 4 - Critic Chain is reviewing the report quality...[/bold cyan]")
    print("[bold magenta]" + "="*50 + "[/bold magenta]")

    state["feedback"] = critic_chain.invoke({
        "report": state['report']
    })

    print("\n[bold yellow]📊 Senior Editorial Critique Output:[/bold yellow]\n", state['feedback'])

    return state


if __name__ == "__main__":
    print("[bold green]🤖 Multi-Agent Research System Online![/bold green]")
    user_topic = input("\nEnter a research topic: ")
    
    if user_topic.strip():
        run_research_pipeline(user_topic)
    else:
        print("[red]Topic cannot be empty.[/red]")