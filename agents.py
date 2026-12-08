from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search , scrape_url
from dotenv import load_dotenv
load_dotenv()

llm=ChatGroq(model="openai/gpt-oss-120b",temperature=0,reasoning_format="parsed")


#1st agent
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search] ,
        system_prompt=(
            "You are a research search agent. Use web_search to gather information, "
            "and ALWAYS include the exact raw URLs alongside every title and summary in your final response. "
            "Never omit or shorten URLs."
        )
    )

#2nd agent
def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url],
        system_prompt=(
            "You are a web reader agent. Extract the top 1 to 2 most relevant URLs from the provided search results "
            "and immediately call scrape_url on them. Never ask the user for a URL."
        )
    )

# writer chain
witer_prompt=ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured and insightful reports."),
    ("human", """Write a detailed research report on the topic below.

Topic: {topic}

Research Gathered:
{research}

Structure the report as:
- Introduction
- Key Findings (minimum 3 well-explained points)
- Conclusion
- Sources (list all URLs found in the research)

Be detailed, factual and professional."""), 
])

writer_chain=witer_prompt | llm | StrOutputParser()

#critic chain

critic_prompt= ChatPromptTemplate.from_messages([
     ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...
- ...

Areas to Improve:
- ...
- ...

One line verdict:
..."""),
])
critic_chain=critic_prompt | llm | StrOutputParser()