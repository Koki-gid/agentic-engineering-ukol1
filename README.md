# Web Research Pipeline

Praktická ukázka **multi-agent orchestrace** pomocí Anthropic SDK (Claude). Uživatel zadá téma, systém automaticky prohledá web, analyzuje obsah a vygeneruje strukturovaný Markdown report.

## Architektura a orchestrační vzory

```
main.py
  └── Supervisor Agent (pipeline/supervisor.py)
        │
        ├── [SEQUENTIAL]  Požadavek na navržení URL → Claude
        │
        ├── [SWARM / PARALLEL]  N scraper agentů běží současně
        │       ├── Scraper Agent 1 → fetch URL
        │       ├── Scraper Agent 2 → fetch URL
        │       └── Scraper Agent N → fetch URL
        │
        ├── [LOOP]  Opakuj, dokud není dostatek dat (max 3 iterace)
        │
        ├── [CONDITIONAL]  Pokud ≥3 úspěšné zdroje → exit loop
        │
        ├── [SEQUENTIAL]  Analyzer Agent → analýza obsahu
        │
        └── [SEQUENTIAL]  Reporter Agent → generování reportu
```

### Implementované vzory

| Vzor | Soubor | Popis |
|------|--------|-------|
| **Supervisor** | `supervisor.py` | Hlavní agent koordinuje vše ostatní |
| **Swarm / Parallel** | `supervisor.py` → `_run_scraper_swarm()` | Scrapeři běží paralelně přes `ThreadPoolExecutor` |
| **Loop** | `supervisor.py` → `for iteration in range(...)` | Opakování sběru dat, dokud není splněna podmínka |
| **Conditional** | `supervisor.py` → `if len(successful) >= MIN_SUCCESSFUL_SOURCES` | Podmíněné ukončení smyčky |
| **Sequential** | `analyzer.py` → `reporter.py` | Analýza a report se spouštějí v pořadí |

## Technologie

- **Python 3.11+**
- **OpenAI SDK** (`openai`) — volání GPT API
- **requests + BeautifulSoup4** — scraping webových stránek
- **python-dotenv** — správa API klíče

## Instalace

```bash
# 1. Klonujte repozitář
git clone <url>
cd "ukol 1"

# 2. Vytvořte virtuální prostředí
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Nainstalujte závislosti
pip install -r requirements.txt

# 4. Nastavte API klíč
cp .env.example .env
# Editujte .env a doplňte váš OPENAI_API_KEY
```

## Použití

```bash
# Interaktivní režim (výchozí limit 10 000 tokenů)
python main.py

# Přímo s tématem
python main.py "nejlepší Python frameworky 2025"

# Vlastní token limit
python main.py --limit 5000 "umělá inteligence v medicíně"
python main.py --limit 20000 "kvantové počítače"
```

## Token budget

Pipeline automaticky sleduje spotřebu tokenů napříč všemi agenty. Jakmile je limit překročen:
- sběr dat se zastaví
- analýza a report se vygenerují z toho, co bylo staženo
- výsledný soubor obsahuje poznámku o zkrácení

Výchozí limit je **10 000 tokenů**. Změnit ho lze přes `--limit` nebo přímo v `main.py`.

Report se uloží do složky `reports/` ve formátu Markdown.

## Struktura projektu

```
ukol 1/
├── main.py                  # Vstupní bod
├── pipeline/
│   ├── __init__.py
│   ├── supervisor.py        # Supervisor + Swarm + Loop + Conditional
│   ├── analyzer.py          # Sequential: analýza obsahu
│   ├── reporter.py          # Sequential: generování reportu
│   └── tools.py             # Web scraping nástroje
├── reports/                 # Vygenerované reporty (gitignored)
├── requirements.txt
├── .env.example
└── README.md
```
