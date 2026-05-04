"""Reporter agent — generates the final Markdown research report."""

from datetime import datetime
from pathlib import Path

from openai import OpenAI

from . import budget

client = OpenAI()
MODEL = "gpt-4o-mini"
REPORTS_DIR = Path("reports")


def generate_report(topic: str, analysis: str, results: list[dict]) -> str:
    successful = [r for r in results if r["success"]]
    sources_md = "\n".join(f"- [{r['title']}]({r['url']})" for r in successful)

    if budget.is_exceeded():
        report = (
            f"# {topic}\n\n"
            f"> **Poznámka:** Report byl zkrácen — token limit byl dosažen během zpracování.\n\n"
            f"## Analýza\n\n{analysis}\n\n"
            f"## Zdroje\n\n{sources_md or 'Žádné zdroje.'}"
        )
    else:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=2048,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Jsi agent pro tvorbu reportů. Vytváříš profesionální, "
                        "přehledné výzkumné reporty ve formátu Markdown."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Na základě níže uvedené analýzy vytvoř kompletní výzkumný report v češtině "
                        f"o tématu: \"{topic}\"\n\n"
                        "Report musí obsahovat:\n"
                        "- Nadpis a datum\n"
                        "- Shrnutí (Executive Summary)\n"
                        "- Hlavní zjištění (rozdělená do sekcí)\n"
                        "- Závěr\n"
                        "- Seznam zdrojů\n\n"
                        f"Analýza:\n{analysis}\n\n"
                        f"Zdroje:\n{sources_md}"
                    ),
                },
            ],
        )
        budget.add(response.usage.total_tokens)
        report = response.choices[0].message.content

    REPORTS_DIR.mkdir(exist_ok=True)
    safe_topic = topic[:40].replace(" ", "_").lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = REPORTS_DIR / f"report_{safe_topic}_{timestamp}.md"
    filepath.write_text(report, encoding="utf-8")
    print(f"[REPORTER] Report uložen: {filepath}")

    return report
