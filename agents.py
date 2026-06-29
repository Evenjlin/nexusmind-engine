import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search, scrape_url
from rich import print

# Load environment keys (.env)
load_dotenv()

# Model setup - Initialize Gemini 2.5 Flash as our core model
# Setting temperature=0 ensures exact facts, perfect for research
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.2,
    max_retries=6  
)

# --- 1st Agent: Search Agent Graph ---
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search],
        system_prompt=(
            "You are an expert search assistant. Use your web_search tool to find information. "
            "CRITICAL: You must explicitly include the source URLs/links in your final response text "
            "so the next agent can read and scrape them. Do not omit the URLs."
        )
    )


# --- 2nd Agent: Reader Agent Graph ---
def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url],
        system_prompt=(
            "You are a meticulous content reader. Look at the search results provided, "
            "identify the most relevant HTTP/HTTPS URL links, and use your scrape_url tool "
            "directly on those links to get the core webpage text. Do not summarize from memory; "
            "always execute your scrape tool on an extracted URL."
        )
    )


# --- 3rd Component: Writer Chain (LCEL Pipe Syntax) ---
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured, and highly accurate reports."),
    ("human", """Write a detailed research report on the topic below. 

CRITICAL TIMELINE CONTEXT: The current year is 2026. Evaluate all gathered research with this timeline in mind. Do not misrepresent historical events from 2023-2025 as happening in the future.

Topic: {topic}

Research Gathered:
{research}

Structure the report as:
- Introduction
- Key Findings (minimum 3 well-explained points with correct historical dates)
- Conclusion
- Sources (list all URLs found in the research)

Be detailed, factual, and chronologically accurate."""),
])

writer_chain = writer_prompt | llm | StrOutputParser()


# --- 4th Component: Critic Chain (LCEL Pipe Syntax) ---
critic_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a sharp and constructive research critic. Be honest, chronologically precise, and specific."),
    ("human", """Review the research report below and evaluate it strictly based on depth, factual correctness, and chronological timeline accuracy for the year 2026.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...

Areas to Improve:
- ...

One line verdict:
..."""),
])

critic_chain = critic_prompt | llm | StrOutputParser()

print("[bold green]🚀 LangChain 1.0 (LangGraph-backed) Agents and Chains Initialized Successfully![/bold green]")

# --- Local Validation Test Block ---
if __name__ == "__main__":
    from langchain_core.messages import HumanMessage
    import asyncio
    
    print("\n[bold yellow]🕵️‍♂️ Initiating Multi-Agent Integration Tests...[/bold yellow]\n")

    # 1. Instantiate the agents
    search_agent = build_search_agent()
    reader_agent = build_reader_agent()
    
    # 2. Test the Search Agent Graph Execution
    print("[bold blue][Testing Search Agent][/bold blue] Querying: 'Top tech trends in 2026'...")
    try:
        # LangChain 1.0 agents require an explicit list of historical messages passed in
        search_result = search_agent.invoke({
            "messages": [HumanMessage(content="Find me the top 3 tech trends dominating headlines in 2026.")]
        })
        
        # Pull the final assistant response from the graph execution message stream
        final_search_reply = search_result["messages"][-1].content
        print("\n[green]✓ Search Agent executed successfully! Final Thought Output:[/green]")
        print(final_search_reply[:600] + "\n... [Truncated Summary]\n")
        
    except Exception as e:
        print(f"[red]✗ Search Agent graph crashed during runtime iteration: {e}[/red]")
        
    # 3. Test the Writer and Critic Static Pipe Pipelines
    print("-" * 50)
    print("[bold blue][Testing Writer & Critic Pipeline Assembly][/bold blue] Compiling sample data...")
    
    mock_topic = "Quantum Leap Advancements"
    mock_research_notes = (
        "1. URL: https://example.com/quantum - Scientists in 2026 achieved logical qubit coherence stable for over 10 minutes.\n"
        "2. URL: https://techy-news.org - Fault-tolerant computing metrics surpassed expectations using topological silicon architectures."
    )
    
    try:
        # Invoke Writer Pipe
        draft_report = writer_chain.invoke({"topic": mock_topic, "research": mock_research_notes})
        print("\n[green]✓ Writer Chain compiled report output successfully![/green]")
        
        # Feed Draft directly into Critic Pipe
        critique_review = critic_chain.invoke({"report": draft_report})
        print("[green]✓ Critic Chain analyzed report successfully! Score Breakdown:[/green]")
        print(critique_review)
        
    except Exception as e:
        print(f"[red]✗ Sequential generation chain crashed: {e}[/red]")