# Business Research Agent

An agent that takes a business name, searches public web sources, and writes a
cited 1-page brief: what they sell, who their customers are, their online
presence, and 3 growth ideas. Anything it cannot verify is flagged.

## How it works

1. **Search**: `search_web` runs five searches (website, products, customers,
   social media, news) and collects public sources.
2. **Read**: `read_page` reads the text of the top pages for more detail.
3. **Write with citations**: the sources are numbered and sent to the AI model
   (gpt-oss-120b via Groq). It must use only those sources and put a number like
   `[2]` after each claim.
4. **Flag unverified points**: any claim the sources do not support goes into an
   "Unverified or could not confirm" section instead of being stated as fact.
5. **Output**: the brief and a numbered source list are saved as `brief-<company>.md`.

## Run it

```bash
pip install -r requirements.txt
set GROQ_API_KEY=your_key      # PowerShell: $env:GROQ_API_KEY="your_key"
python agent.py "Company Name"
```

## Example

See the generated `brief-*.md` file in this repo.

## Limitations

- The brief is only as good as the public sources found by search.
- Growth ideas are suggestions grounded in cited facts, not guarantees.
- Always check important facts against the linked sources.
