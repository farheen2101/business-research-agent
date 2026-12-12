import re
import sys
from datetime import date

import requests
from ddgs import DDGS
from groq import Groq

sys.stdout.reconfigure(encoding="utf-8")

client = Groq()  # reads GROQ_API_KEY from the environment
MODEL = "openai/gpt-oss-120b"
HEADERS = {"User-Agent": "Mozilla/5.0 (research-agent demo)"}


# Step 1: search tool - finds public sources about the business
def search_web(query, max_results=5):
    try:
        results = DDGS().text(query, max_results=max_results)
    except Exception as error:
        print(f"[Search failed] {query}: {error}")
        return []
    return [
        {"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")}
        for r in results
    ]


# Step 2: page reader tool - reads the text of a web page
def read_page(url, max_chars=1500):
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
    except Exception:
        return ""
    text = re.sub(r"(?s)<(script|style|noscript).*?</\1>", " ", response.text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]


# Step 3: collect sources for the business
def gather_sources(company):
    queries = [
        f"{company} official website",
        f"{company} products and services",
        f"{company} customers target audience",
        f"{company} Instagram LinkedIn social media",
        f"{company} news",
    ]
    sources, seen = [], set()
    for query in queries:
        for item in search_web(query):
            if item["url"] and item["url"] not in seen:
                seen.add(item["url"])
                sources.append(item)
        print(f"[Searched] {query}")

    sources = sources[:12]
    # read the full text of the top 4 pages for more detail
    for item in sources[:4]:
        item["excerpt"] = read_page(item["url"])
        print(f"[Read] {item['url']}")
    return sources


# Step 4: ask the AI to write a cited brief using ONLY those sources
def write_brief(company, sources):
    source_text = ""
    for number, s in enumerate(sources, start=1):
        extra = f"\nExcerpt: {s['excerpt']}" if s.get("excerpt") else ""
        source_text += (
            f"[{number}] {s['title']}\nURL: {s['url']}\n"
            f"Snippet: {s['snippet']}{extra}\n\n"
        )

    prompt = f"""You are a business research analyst. Write a 1-page brief on "{company}"
using ONLY the numbered sources below. Do not use outside knowledge.

Rules:
- Put the source number in square brackets after every factual claim, like [2].
- If a fact is not clearly supported by the sources, do NOT state it as fact.
  Put it in the "Unverified" section instead.
- Keep the brief under 400 words.

Use exactly these markdown sections:
## What they sell
## Who their customers are
## Online presence
## 3 growth ideas
(Growth ideas are suggestions. Base each on a cited fact.)
## Unverified or could not confirm
(List every point you could not verify from the sources.)

Sources:
{source_text}
"""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def main():
    company = " ".join(sys.argv[1:]).strip() or input("Business name: ").strip()
    if not company:
        print("Please enter a business name.")
        return

    print(f"\nResearching {company}...\n")
    sources = gather_sources(company)
    if not sources:
        print("No sources found. Check your internet connection.")
        return

    brief = write_brief(company, sources)

    source_list = "\n".join(
        f"[{n}] {s['title']} - {s['url']}" for n, s in enumerate(sources, start=1)
    )
    report = (
        f"# Research Brief: {company}\n"
        f"*Generated on {date.today()}*\n\n{brief}\n\n## Sources\n{source_list}\n"
    )

    filename = "brief-" + re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-") + ".md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(report)

    print("\n" + report)
    print(f"Saved to {filename}")


if __name__ == "__main__":
    main()
