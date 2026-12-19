# YearLens AI

Evidence-based year-in-review assistant built for PromptWars. Reflect on your year, question AI conclusions, and turn insights into realistic next-year actions.

## Live prototype
https://yearlens-ai-cqhdvbuk3pw67zugnfldsb.streamlit.app/

## Features
- Synthetic demo dataset and CSV, TXT, ICS and journal input.
- Monthly activity, workload and reported stress dashboard.
- Gemini analysis and conversational Q&A with evidence IDs and source explorer.
- User corrections, analysis versions and dependent plan invalidation.
- Privacy-filtered shareable story with contact redaction and review before download.

## Architecture
```mermaid
flowchart TD
 A[CSV / TXT / ICS / journal] --> B[Bounded parser and evidence IDs]
 B --> C[Dashboard]
 B --> D[Gemini analysis]
 D --> E[Evidence ID validation]
 E --> F[Chat and user corrections]
 F --> D
 E --> G[Next-year plan]
 B --> H[Public record filter and contact redaction]
 H --> I[Gemini story]
 I --> J[Evidence and contact checks]
 J --> K[User review and download]
```

## Local setup
Python 3.11+ recommended. Install dependencies using `python -m pip install -r requirements.txt`. Create a local `.env` containing `GEMINI_API_KEY` and optionally `GEMINI_MODEL` (default `gemini-2.5-flash`; use a model available to your account). Never commit credentials. Run `python -m streamlit run app.py`.

## Data format
CSV example: `date,category,activity,hours,stress`. Only available fields are analyzed; other CSV columns are retained. TXT and journal inputs use one record per nonempty line. ICS imports event start and summary. Demo records are synthetic.

## Testing
Run `python -m pytest -v`. Tests cover citation IDs and ranges, source exploration, privacy filtering, prompt construction, workflow transitions, resource bounds and dashboard status. Live Gemini responses and browser accessibility require manual testing.

## Privacy and limitations
Full analysis sends records to Gemini only after consent. Private flags exclude records from the public story, not full analysis. Story generation uses public records only, with heuristic contact redaction; manual review remains necessary. Evidence validation checks citation existence, not factual entailment. Prompt injection resistance is not a guarantee. Data and feedback are session-local. Limits: 10 files, 2 MiB per file, 500 records and 300 KB AI payload. No clinical diagnosis or causal inference is intended.

## Deployment
Deploy `app.py` from the main branch using Streamlit Community Cloud. Set Gemini credentials in deployment secrets, not the repository. Verify the public app in an incognito browser before submission.

## Performance and accessibility (Module 12)
Session-local bounded LRU caches avoid repeated parsing, monthly aggregation, evidence checks and identical successful AI requests. Keys include exact inputs and model; changing data or privacy selection clears relevant caches. The sidebar exposes cache hit/miss counts and a fresh-output control. No cross-user cache or disk persistence is used. Monthly charts have numerical table and plain-text alternatives. Run `python benchmark.py` to reproduce the offline evidence-validation benchmark in BENCHMARK.md; it includes hashing overhead and does not measure live Gemini latency. Run `python -m pytest -v` for regression tests. Full browser accessibility and live API behavior still require manual verification.
