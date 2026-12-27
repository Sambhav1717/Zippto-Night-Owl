# Zippto Night Owl — data analyst build

**Decision:** Night delivery has demand, but loses **₹21.52 per delivered night order** after all scheduled night-store costs. Free delivery lifts night orders per assigned user by **14.85%**, while reducing variable contribution per assigned user by **₹12.48**. End the blanket waiver, test targeted paid service, and right-size overnight capacity city by city.

## Deliverables
| File | Purpose |
|---|---|
| `report.pdf` | Nine-page report: one-page CFO memo, cleaning audit, unit economics, all 12 answers with exact queries, experiment, novelty/forecast, and AI judgment |
| `analysis.py` | Reproducible pandas pipeline, SQLite execution and statistical analysis |
| `queries.sql` | All 12 executable SQLite queries |
| `app.py` | Streamlit dashboard with city, hour band, week and experiment-group filters, drill-down and CSV export |
| `data/` | Compressed cleaned order data and full/idle store-night ledgers for the dashboard |
| `outputs/` | Machine-readable answers, quality audit, city/hour economics, randomized experiment and bonus analyses |
| `verify.py` | Reconciliation / regression checks against the actual audited data |
| `make_report.py` | Rebuild the PDF with reportlab |

## Reproduce
Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Download and extract the supplied [Zippto Night Owl v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip).
Then, from this folder:

```bash
python analysis.py --data /path/to/extracted_dataset
python verify.py
streamlit run app.py
```

A ready-made clean dataset is included, so you can run the dashboard without downloading the source files again. The PDF is already rendered. If you need to regenerate it, run `python make_report.py` on Linux with DejaVu fonts in `/usr/share/fonts/truetype/dejavu`.

## Publish (required by the brief)
1. Create a **new public GitHub repository** named `zippto-night-owl` after the brief unlocks. Do not use an old repository. Do not initialize it with a README if pushing with Git.
2. In this folder, run:

```bash
git init
git add .
git commit -m "Zippto Night Owl data analysis and dashboard"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/zippto-night-owl.git
git push -u origin main
```

   Alternatively use GitHub's **Add file → Upload files** on the new repo, preserving the `data/` and `outputs/` folders. The largest file is about 12 MB.
3. Open [Streamlit Community Cloud](https://share.streamlit.io/), connect GitHub, select the new repository, branch `main`, and main file `app.py`. Deploy and verify the live dashboard is public.
4. Submit the public repo URL, the deployed Streamlit URL, and the public report URL `https://github.com/YOUR_USERNAME/zippto-night-owl/blob/main/report.pdf`. Replace the username and deployment URL with actual verified links.

## Definitions
- Study window: 3 Aug to 22 Nov 2026 inclusive; post-launch 28 Sep through 22 Nov.
- Night: IST 00:00 inclusive through 04:00 exclusive.
- Delivered orders only; refund rows linked to original order after dedup and test exclusion.
- GMV is gross. Net GMV subtracts linked refunds. The provided cost-sheet contribution model uses gross GMV less discounts: 22% × (GMV − discount) + delivery fee, minus rider, packaging and every scheduled night store cost. Refund-adjusted margin is a sensitivity, not the primary answer.
- Night fixed costs: 16 enabled stores × 56 nights × ₹2,300; 896 scheduled store-nights. For a zero-order store-night, idle cost is retained separately; group-level allocation uses random assignment shares by city (accounting, not causal). No idle store-nights occur in this input.
- Experiment: user-level ITT; all 42,000 assigned users included. Welch tests for mean differences; clustered delta-method CIs for ratio metrics. Nominal two-sided significance, exploratory secondary metrics.
- Forecast: last-value baseline outperforms linear trend on the 2-week holdout; reported 4-week baseline 3,538 orders/week, alongside trend sensitivity. Not a causal forecast if price/store policy changes.

## Walkthrough
1. **Cleaning:** normalize clock and city labels before dedup; full-row dedup alone removes 1,133 instead of 3,702 order rows.
2. **Margin:** full store-night grid retains overnight costs even without any orders; verify fixed-cost reconciliation.
3. **Experiment:** waiver increases frequency, not significantly conversion; frequency benefit decays, while margin declines. Do not treat fee-waiver impact as causal evidence for launching nights itself.
4. **AI judgment:** the initial AI-generated city normalization missed trailing whitespace and failed validation. Adding strip() resolved it; assertions and independent arithmetic checked the results.

Dataset provenance: supplied India AI Open Round 2 Zippto Night Owl v1.1. No external protected data or credentials in this project.
