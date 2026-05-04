"""
Supervisor agent — orchestrates the full pipeline.

Patterns demonstrated:
  - Supervisor: this agent coordinates all sub-agents
  - Swarm / Parallel: scraper agents run concurrently via ThreadPoolExecutor
  - Loop: keeps gathering sources until content is sufficient (max 3 iterations)
  - Sequential: analyze → report executed in order after data collection
  - Conditional: loop exits early when enough successful sources are found
"""

import json
import re
import concurrent.futures

from openai import OpenAI

from . import budget
from .tools import fetch_url
from .analyzer import analyze_content
from .reporter import generate_report

client = OpenAI()
MODEL = "gpt-4o-mini"

MIN_SUCCESSFUL_SOURCES = 3
MAX_ITERATIONS = 3
PARALLEL_WORKERS = 5


def run_pipeline(topic: str) -> str:
    """Entry point called by main.py."""
    print(f"\n{'='*60}")
    print(f"[SUPERVISOR] Téma výzkumu: {topic}")
    print(f"[SUPERVISOR] Token budget: {budget.status()}")
    print(f"{'='*60}")

    all_results: list[dict] = []

    # ── LOOP ──────────────────────────────────────────────────────────────────
    for iteration in range(1, MAX_ITERATIONS + 1):
        if budget.is_exceeded():
            print(f"[SUPERVISOR] Token limit dosažen ({budget.status()}) — ukončuji sběr dat.")
            break

        print(f"\n[SUPERVISOR] Iterace {iteration}/{MAX_ITERATIONS} | {budget.status()}")

        # SEQUENTIAL step 1: ask model to suggest URLs
        urls = _suggest_urls(topic, already_scraped=[r["url"] for r in all_results])
        if not urls:
            print("[SUPERVISOR] Žádné nové URL k prozkoumání.")
            break

        # PARALLEL / SWARM step: scrape all URLs concurrently
        print(f"[SUPERVISOR] Spouštím {len(urls)} scraper agentů paralelně…")
        batch_results = _run_scraper_swarm(urls)
        all_results.extend(batch_results)

        successful = [r for r in all_results if r["success"]]
        print(f"[SUPERVISOR] Celkem úspěšných zdrojů: {len(successful)} | {budget.status()}")

        # CONDITIONAL: exit loop when we have enough data
        if len(successful) >= MIN_SUCCESSFUL_SOURCES:
            print("[SUPERVISOR] Dostatek dat — opouštím smyčku.")
            break
        else:
            print("[SUPERVISOR] Málo dat — pokračuji v další iteraci…")

    # ── SEQUENTIAL: analyze then report ──────────────────────────────────────
    if budget.is_exceeded():
        print(f"\n[SUPERVISOR] Token limit dosažen před analýzou — generuji zkrácený report.")

    print(f"\n[SUPERVISOR] Spouštím sekvenční analýzu… | {budget.status()}")
    analysis = analyze_content(topic, all_results)

    print(f"[SUPERVISOR] Generuji finální report… | {budget.status()}")
    report = generate_report(topic, analysis, all_results)

    return report


# ── helpers ───────────────────────────────────────────────────────────────────

def _suggest_urls(topic: str, already_scraped: list[str]) -> list[str]:
    """Ask model to suggest concrete URLs for the topic."""
    if budget.is_exceeded():
        return []

    exclusion = ""
    if already_scraped:
        exclusion = f"\nVynech tyto již navštívené URL: {', '.join(already_scraped)}"

    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=512,
        messages=[{
            "role": "user",
            "content": (
                f"Téma výzkumu: \"{topic}\"\n"
                f"Navrhni 5 konkrétních, existujících URL pro sběr informací o tomto tématu. "
                f"Preferuj Wikipedii, oficiální dokumentaci, renomované blogy a zpravodajské weby. "
                f"{exclusion}\n"
                f"Odpověz POUZE jako JSON pole řetězců, např. [\"https://...\", ...]"
            ),
        }],
    )

    budget.add(response.usage.total_tokens)

    text = response.choices[0].message.content.strip()
    match = re.search(r"\[.*?\]", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return []


def _run_scraper_swarm(urls: list[str]) -> list[dict]:
    """Run one scraper agent per URL in parallel (swarm pattern)."""
    results: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
        future_to_url = {executor.submit(fetch_url, url): url for url in urls}
        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            try:
                result = future.result()
            except Exception as exc:
                result = {"success": False, "url": url, "error": str(exc)}
            status = "OK  " if result["success"] else "FAIL"
            print(f"  [SCRAPER {status}] {url}")
            results.append(result)
    return results
