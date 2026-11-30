# Capital Budgeting and Investment Appraisal Decision Support

Streamlit decision-support dashboard for project investment appraisal. Users enter financial assumptions and evaluate project cash flows, NPV, IRR, payback, profitability index, scenarios, sensitivity, and optional GenAI interpretation.

## Features
- Inputs for initial investment, project life, annual revenue and operating costs, salvage, discount rate, tax, depreciation, revenue growth, and cost growth.
- NPV, IRR, payback period, discounted payback, and profitability index.
- Annual cash-flow table, cash-flow chart, and cumulative cash-flow chart.
- Optimistic, base, and pessimistic scenarios.
- One-factor sensitivity analysis for revenue, operating costs, discount rate, and initial investment.
- Sensitivity ranking by NPV range.
- Optional OpenAI-generated managerial report.
- CSV downloads of cash flows, scenario results, and sensitivity results.

## Run locally
Python 3.12 is recommended.

```bash
python -m venv .venv
```
Windows:
```powershell
.venv\Scripts\activate
```
macOS/Linux:
```bash
source .venv/bin/activate
```
Install and launch:
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Community Cloud
1. Push the project to GitHub.
2. Create a Streamlit Community Cloud app and select this repository and branch.
3. Set main file to `app.py`.
4. In Advanced Settings, choose **Python 3.12**.
5. Deploy.

## Simplified model conventions
- Year 0 is the negative initial investment.
- Revenue and costs grow annually from the Year-1 input.
- EBITDA = revenue minus operating costs.
- Simplified taxable income = EBITDA minus annual depreciation.
- Tax = max(0, taxable income × tax rate); tax loss carryforwards are not modeled.
- Operating cash flow = EBITDA minus modeled tax.
- Salvage value is added in the final year with no separate disposal-tax treatment.
- NPV discounts the full cash-flow series at the selected rate.
- IRR uses a numerical sign-change search and may be unavailable for some cash-flow patterns.
- Payback periods are interpolated within the recovery year.
- PI is PV of positive future cash flows divided by initial investment.

## Limitations
This is a classroom/managerial illustration, not a full financial model. It does not explicitly model working capital, financing cash flows, inflation, tax-loss carryforward, detailed depreciation schedules, or disposal taxes. IRR can be ambiguous for non-conventional cash flows. Results are assumption-dependent and require financial, operational, market, legal, and tax due diligence.

## Optional GenAI advisor
Provide an API key in the AI Advisor tab or set `OPENAI_API_KEY` in Streamlit secrets/environment. Example secrets:
```toml
OPENAI_API_KEY = "your-api-key"
```
Never commit API keys to GitHub. The AI report is advisory and is generated only after the user clicks the report button.

## Suggested classroom exercise
1. Record base-case results.
2. Create optimistic and pessimistic assumptions.
3. Compare NPV and IRR across scenarios.
4. Review sensitivity ranking and identify assumptions with greatest influence.
5. Discuss acceptance, rejection, or reconsideration and the additional evidence required.

