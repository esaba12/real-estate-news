# script_gen.py

import os
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_KEY:
    raise RuntimeError("Set OPENAI_API_KEY in your .env")

client = OpenAI(api_key=OPENAI_KEY)

def first_sentence(text: str) -> str:
    """First sentence of an article, without the trailing period.

    Splits only where a period is followed by whitespace, so figures such as
    "4.5%" or "$1.2B" and abbreviations without a space aren't cut in half.
    """
    return re.split(r"\.\s", text.strip(), maxsplit=1)[0].rstrip(".")


# Market‐update prompt
def make_market_update(articles: list[dict]) -> str:
    """
    Given a list of filtered articles, returns a ~300–400 word
    market update script (2–3 min).
    """
    bullets = []
    for art in articles:
        first_sent = first_sentence(art["text"])
        bullets.append(f"- {art['title']}: {first_sent}.")
    bullets_text = "\n".join(bullets)

    prompt = f"""
You are a commercial-real-estate market analyst. 
Here are recent headlines (Los Angeles + national), excluding specific deals:
{bullets_text}

Write a 300-400 word spoken update (about 2-3 minutes) that:
• Summarizes overall market trends and data (rents, vacancy, investment sentiment)
• Speaks in a warm, professional tone
• Ends with a call-to-action, e.g. “If you’d like deeper insights, DM me!”
Do NOT mention individual transactions or deal details. Ensure that this post will flow naturally for spoken language. Do not include any hashtags or emojis as this is just a script to be read aloud.
""".strip()

    resp = client.chat.completions.create(
        # gpt parameters, adjust as needed
        model="gpt-3.5-turbo",
        messages=[{"role":"user", "content": prompt}],
        max_tokens=700,  # 300-400 words is ~550 tokens; 400 cut the script off before the call-to-action
        temperature=0.7,
    )
    return resp.choices[0].message.content.strip()


if __name__ == "__main__":
    # Quick test of consolidated update
    from news import get_weekly_articles
    articles = get_weekly_articles()
    print(make_market_update(articles))
