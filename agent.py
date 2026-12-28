"""The agent: write SQL, run it, and fix it if it fails."""
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

from database import UnsafeQuery, get_schema, run_query

load_dotenv()
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
MAX_TRIES = 3

PROMPT = """You write SQLite queries.
Database tables:
{schema}

Rules:
- Return only one SELECT query. No explanation, no markdown.
- Use only the tables and columns shown above.
- Return only the columns the question asks for.
- Sales or revenue means SUM(quantity * unit_price) from order_items.
- order_date is text in YYYY-MM-DD format.
- If the question cannot be answered from these tables, reply exactly: CANNOT_ANSWER
"""


def clean(text):
    return text.strip().replace("```sql", "").replace("```", "").strip()


def ask(question):
    llm = ChatGroq(model=MODEL, temperature=0, max_retries=5)
    messages = [("system", PROMPT.format(schema=get_schema())), ("human", question)]
    result = {"sql": "", "data": None, "error": None, "tries": 0}

    for attempt in range(1, MAX_TRIES + 1):
        result["tries"] = attempt
        sql = clean(llm.invoke(messages).content)
        result["sql"] = sql

        if sql == "CANNOT_ANSWER":
            result["error"] = "I cannot answer this from the database."
            return result
        try:
            result["data"] = run_query(sql)
            result["error"] = None
            return result
        except UnsafeQuery as e:
            result["error"] = str(e)
            return result  # never retry a dangerous query
        except Exception as e:
            result["error"] = str(e)
            messages.append(("ai", sql))
            messages.append(("human", f"That query failed with: {e}. Send the fixed query only."))

    return result


def explain(question, sql):
    """Explain the SQL in simple English."""
    llm = ChatGroq(model=MODEL, temperature=0, max_retries=3)
    return llm.invoke([
        ("system", "Explain this SQL in 3 short points using very simple English."),
        ("human", f"Question: {question}\nSQL: {sql}"),
    ]).content
