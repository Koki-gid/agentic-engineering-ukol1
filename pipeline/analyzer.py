"""Sequential analyzer agent — synthesizes scraped content."""

from openai import OpenAI

from . import budget

client = OpenAI()
MODEL = "gpt-4o-mini"


def analyze_content(topic: str, results: list[dict]) -> str:
    successful = [r for r in results if r["success"]]

    if not successful:
        return "Nebyla sesbírána žádná data pro analýzu."

    if budget.is_exceeded():
        titles = ", ".join(r["title"] for r in successful)
        return f"Token limit dosažen před analýzou. Sesbírané zdroje: {titles}"

    sources_text = "\n\n---\n\n".join(
        f"### {r['title']} ({r['url']})\n{r['content'][:2000]}"
        for r in successful
    )

    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=2048,
        messages=[
            {
                "role": "system",
                "content": (
                    "Jsi analytický agent. Dostaneš obsah z více webových zdrojů "
                    "a tvým úkolem je extrahovat a strukturovat klíčové informace."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Téma: \"{topic}\"\n\n"
                    "Analyzuj níže uvedený obsah a vyextrahuj:\n"
                    "1. Klíčová fakta a zjištění\n"
                    "2. Hlavní trendy a témata\n"
                    "3. Důležité statistiky nebo datové body\n"
                    "4. Odborné názory nebo doporučení\n"
                    "5. Případné kontroverze nebo debaty\n\n"
                    f"Obsah zdrojů:\n{sources_text}"
                ),
            },
        ],
    )

    budget.add(response.usage.total_tokens)
    return response.choices[0].message.content
