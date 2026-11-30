import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from io import BytesIO

st.set_page_config(page_title="Capital Budgeting & Investment Appraisal", page_icon="📊", layout="wide")

# -------------------- Financial model --------------------
def build_cashflows(capex, years, revenue_1, operating_cost_1, salvage, discount_rate,
                   tax_rate, depreciation, revenue_growth, cost_growth):
    rows = []
    cashflows = [-float(capex)]
    for year in range(1, int(years) + 1):
        revenue = revenue_1 * ((1 + revenue_growth) ** (year - 1))
        operating_cost = operating_cost_1 * ((1 + cost_growth) ** (year - 1))
        ebitda = revenue - operating_cost
        taxable_income = ebitda - depreciation
        tax = max(0, taxable_income * tax_rate)
        operating_cf = ebitda - tax
        terminal_salvage = salvage if year == years else 0
        net_cf = operating_cf + terminal_salvage
        cashflows.append(net_cf)
        rows.append({"Year": year, "Revenue": revenue, "Operating Costs": operating_cost,
                    "EBITDA": ebitda, "Depreciation": depreciation, "Tax": tax,
                    "Operating Cash Flow": operating_cf, "Salvage Value": terminal_salvage,
                    "Net Cash Flow": net_cf})
    df = pd.DataFrame(rows)
    df["Discount Factor"] = [(1 / (1 + discount_rate) ** y) for y in df["Year"]]
    df["Discounted Cash Flow"] = df["Net Cash Flow"] * df["Discount Factor"]
    df["Cumulative Cash Flow"] = np.cumsum(cashflows[1:]) - capex
    df["Cumulative Discounted Cash Flow"] = np.cumsum(df["Discounted Cash Flow"]) - capex
    return df, cashflows


def npv(rate, cashflows):
    return sum(cf / ((1 + rate) ** t) for t, cf in enumerate(cashflows))



def irr(cashflows):
    # Find a conventional IRR by scanning then bisecting a sign-change interval.
    grid = np.linspace(-0.95, 5.0, 1500)
    vals = [npv(r, cashflows) for r in grid]
    for i in range(len(grid) - 1):
        if vals[i] == 0:
            return grid[i]
        if vals[i] * vals[i + 1] < 0:
            lo, hi = grid[i], grid[i + 1]
            for _ in range(100):
                mid = (lo + hi) / 2
                if npv(lo, cashflows) * npv(mid, cashflows) <= 0:
                    hi = mid
                else:
                    lo = mid
            return (lo + hi) / 2
    return None



def payback(cashflows, discounted=False, rate=0):
    flows = [cashflows[0]]
    if discounted:
        flows += [cf / (1 + rate) ** t for t, cf in enumerate(cashflows[1:], start=1)]
    else:
        flows += cashflows[1:]
    cumulative = np.cumsum(flows)
    for i in range(1, len(cumulative)):
        if cumulative[i] >= 0:
            prev = cumulative[i - 1]
            current_flow = flows[i]
            if current_flow == 0:
                return float(i)
            return (i - 1) + abs(prev) / current_flow
    return None


def evaluate(capex, years, rev, costs, salvage, rate, tax, dep, rg, cg):
    df, cf = build_cashflows(capex, years, rev, costs, salvage, rate, tax, dep, rg, cg)
    n = npv(rate, cf)
    irr_val = irr(cf)
    simple_pb = payback(cf)
    discounted_pb = payback(cf, True, rate)
    pv_positive = sum(max(cf[t], 0) / (1 + rate) ** t for t in range(1, len(cf)))
    pi = pv_positive / capex if capex > 0 else np.nan
    total_profit = sum(cf[1:]) - capex
    roi = total_profit / capex if capex > 0 else np.nan
    return {"df": df, "cashflows": cf, "NPV": n, "IRR": irr_val,
            "Payback": simple_pb, "Discounted Payback": discounted_pb,
            "PI": pi, "ROI": roi, "Total Profit": total_profit}


def money(x, symbol):
    if x is None or pd.isna(x): return "N/A"
    return f"{symbol}{x:,.0f}"


def format_rate(x):
    return "N/A" if x is None or pd.isna(x) else f"{x:.1%}"


def chart_style(ax, title, ylabel=None):
    ax.set_title(title, fontsize=13, pad=12)
    if ylabel: ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

# -------------------- Sidebar --------------------
st.title("📊 Capital Budgeting and Investment Appraisal")
st.caption("Interactive managerial decision-support dashboard for evaluating investment projects.")
with st.sidebar:
    st.header("Project Assumptions")
    symbol = st.selectbox("Currency", ["₹", "$", "€", "£", "¥"], index=0)
    capex = st.number_input("Initial Investment", min_value=1.0, value=1_000_000.0, step=50_000.0)
    years = st.slider("Project Life (years)", min_value=2, max_value=20, value=5)
    revenue_1 = st.number_input("Year 1 Revenue", min_value=0.0, value=600_000.0, step=25_000.0)
    costs_1 = st.number_input("Year 1 Operating Costs", min_value=0.0, value=350_000.0, step=25_000.0)
    salvage = st.number_input("Terminal Salvage Value", min_value=0.0, value=100_000.0, step=10_000.0)
    discount_rate = st.slider("Discount Rate (%)", min_value=0.0, max_value=40.0, value=12.0, step=0.5) / 100
    tax_rate = st.slider("Tax Rate (%)", min_value=0.0, max_value=50.0, value=25.0, step=1.0) / 100
    depreciation = st.number_input("Annual Depreciation", min_value=0.0, value=150_000.0, step=10_000.0)
    revenue_growth = st.slider("Annual Revenue Growth (%)", min_value=-30.0, max_value=60.0, value=8.0, step=1.0) / 100
    cost_growth = st.slider("Annual Operating Cost Growth (%)", min_value=-20.0, max_value=50.0, value=5.0, step=1.0) / 100
    st.divider()
    st.caption("Model assumes cash flows occur at year-end. Tax is applied only to positive taxable income. Salvage value is added in the final year without disposal-tax adjustment.")


base = evaluate(capex, years, revenue_1, costs_1, salvage, discount_rate, tax_rate,
                depreciation, revenue_growth, cost_growth)
df = base["df"]
cf = base["cashflows"]


# -------------------- KPIs --------------------
st.subheader("Investment Decision Snapshot")
col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("Net Present Value", money(base["NPV"], symbol), delta="Accept" if base["NPV"] > 0 else "Reject", delta_color="normal" if base["NPV"] > 0 else "inverse")
col2.metric("IRR", format_rate(base["IRR"]), delta=f"vs hurdle {discount_rate:.1%}" if base["IRR"] is not None else None)
col3.metric("Profitability Index", f"{base['PI']:.2f}" if pd.notna(base["PI"]) else "N/A")
col4.metric("Payback Period", f"{base['Payback']:.2f} yrs" if base["Payback"] is not None else "Not recovered")
col5.metric("Discounted Payback", f"{base['Discounted Payback']:.2f} yrs" if base["Discounted Payback"] is not None else "Not recovered")
col6.metric("ROI", format_rate(base["ROI"]))
if base["NPV"] > 0 and base["IRR"] is not None and base["IRR"] > discount_rate:
    st.success("Indicative decision: the project passes both NPV and IRR criteria under the current assumptions.")
else:
    st.warning("Indicative decision: the project does not pass both NPV and IRR criteria under the current assumptions. Review assumptions and risks.")


# -------------------- Tabs --------------------
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📈 Overview", "💰 Cash Flows", "📊 Scenarios", "🌡️ Sensitivity", "🧮 Break-even", "📋 Data & Advisor"])

with tab1:
    st.markdown("### Project Financial Profile")
    k1, k2 = st.columns(2)
    with k1:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        years_axis = df["Year"]
        ax.bar(years_axis, df["Revenue"], label="Revenue")
        ax.bar(years_axis, df["Operating Costs"], label="Operating Costs")
        ax.plot(years_axis, df["EBITDA"], marker="o", linewidth=2, label="EBITDA")
        chart_style(ax, "Revenue, Costs & EBITDA", f"Amount ({symbol})")
        ax.legend(frameon=False)
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    with k2:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.bar(df["Year"], df["Net Cash Flow"], label="Net Cash Flow")
        ax.plot(df["Year"], df["Cumulative Cash Flow"], marker="o", linewidth=2, label="Cumulative Cash Flow")
        ax.axhline(0, linewidth=1)
        chart_style(ax, "Annual & Cumulative Cash Flow", f"Amount ({symbol})")
        ax.legend(frameon=False)
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    st.markdown("### Value Creation and Investment Recovery")
    a, b = st.columns(2)
    with a:
        fig, ax = plt.subplots(figsize=(8, 4))
        vals = [capex, sum(df["Discounted Cash Flow"]), base["NPV"]]
        labels = ["Initial Investment", "PV of Operating CFs", "NPV"]
        ax.bar(labels, vals)
        chart_style(ax, "Present Value Components", f"Amount ({symbol})")
        ax.tick_params(axis="x", rotation=15)
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    with b:
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot([0] + list(df["Year"]), [0] + list(df["Cumulative Cash Flow"]), marker="o", linewidth=2, label="Cumulative CF")
        ax.axhline(0, linestyle="--", linewidth=1, label="Break-even")
        if base["Payback"] is not None:
            ax.axvline(base["Payback"], linestyle=":", linewidth=1.5, label=f"Payback: {base['Payback']:.2f} yrs")
        chart_style(ax, "Investment Recovery Trajectory", "Cumulative cash flow")
        ax.set_xlabel("Year"); ax.legend(frameon=False)
        st.pyplot(fig, use_container_width=True); plt.close(fig)

with tab2:
    st.markdown("### Cash Flow Analytics")
    chart_choice = st.multiselect("Select cash-flow series", ["Revenue", "Operating Costs", "EBITDA", "Tax", "Operating Cash Flow", "Salvage Value", "Net Cash Flow", "Discounted Cash Flow", "Cumulative Cash Flow", "Cumulative Discounted Cash Flow"], default=["Revenue", "Operating Costs", "Net Cash Flow"])
    fig, ax = plt.subplots(figsize=(12, 5))
    for series in chart_choice:
        ax.plot(df["Year"], df[series], marker="o", linewidth=2, label=series)
    ax.axhline(0, linewidth=1, color="gray")
    chart_style(ax, "Selected Cash Flow Metrics by Year", f"Amount ({symbol})")
    ax.legend(ncol=2, frameon=False)
    st.pyplot(fig, use_container_width=True); plt.close(fig)
    st.markdown("### Cash Flow Waterfall (Year 0 through project end)")
    vals = [-capex] + list(df["Net Cash Flow"])
    labels = ["Year 0"] + [f"Year {y}" for y in df["Year"]]
    cumulative = np.cumsum(vals)
    starts = [0] + list(cumulative[:-1])
    fig, ax = plt.subplots(figsize=(12, 4.5))
    for i, (v, start) in enumerate(zip(vals, starts)):
        bottom = min(start, start + v)
        ax.bar(i, abs(v), bottom=bottom, width=0.65)
        ax.text(i, start + v, f"{symbol}{v:,.0f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=8)
    ax.plot(range(len(cumulative)), cumulative, marker="o", linewidth=1.5, label="Cumulative balance")
    ax.axhline(0, linestyle="--", linewidth=1)
    chart_style(ax, "Cash Flow Waterfall & Cumulative Balance", f"Amount ({symbol})")
    ax.set_xticks(range(len(labels)), labels); ax.legend(frameon=False)
    st.pyplot(fig, use_container_width=True); plt.close(fig)
    st.dataframe(df.style.format({c: "{:,.2f}" for c in df.select_dtypes(include="number").columns}), use_container_width=True)
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("Download annual cash-flow table (CSV)", csv, "investment_cashflows.csv", "text/csv")

with tab3:
    st.markdown("### Scenario Analysis")
    st.caption("Illustrative scenarios apply changes to revenue and operating costs. The discount rate and project life remain constant.")
    scenarios = {"Optimistic": (1.15, 0.95), "Base": (1.00, 1.00), "Pessimistic": (0.85, 1.10)}
    scenario_rows = []
    scenario_details = {}
    for name, (r_mult, c_mult) in scenarios.items():
        result = evaluate(capex, years, revenue_1 * r_mult, costs_1 * c_mult, salvage,
                       discount_rate, tax_rate, depreciation, revenue_growth, cost_growth)
        scenario_details[name] = result
        scenario_rows.append({"Scenario": name, "Revenue Adjustment": f"{(r_mult-1):+.0%}", "Cost Adjustment": f"{(c_mult-1):+.0%}",
                             "NPV": result["NPV"], "IRR": result["IRR"], "Payback": result["Payback"], "PI": result["PI"]})
    scenario_df = pd.DataFrame(scenario_rows)
    s1, s2 = st.columns(2)
    with s1:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.bar(scenario_df["Scenario"], scenario_df["NPV"])
        ax.axhline(0, linestyle="--", linewidth=1)
        chart_style(ax, "NPV Across Scenarios", f"NPV ({symbol})")
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    with s2:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        irr_vals = [x * 100 if x is not None else np.nan for x in scenario_df["IRR"]]
        ax.bar(scenario_df["Scenario"], irr_vals)
        ax.axhline(discount_rate * 100, linestyle="--", linewidth=1, label="Hurdle rate")
        chart_style(ax, "IRR Across Scenarios", "IRR (%)")
        ax.legend(frameon=False)
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    s3, s4 = st.columns(2)
    with s3:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        pb = [x if x is not None else np.nan for x in scenario_df["Payback"]]
        ax.bar(scenario_df["Scenario"], pb)
        chart_style(ax, "Payback Across Scenarios", "Years")
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    with s4:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        pi_values = scenario_df["PI"]
        ax.bar(scenario_df["Scenario"], pi_values)
        ax.axhline(1, linestyle="--", linewidth=1, label="PI = 1 threshold")
        chart_style(ax, "Profitability Index Across Scenarios", "PI")
        ax.legend(frameon=False)
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    st.dataframe(scenario_df.style.format({"NPV": lambda x: f"{symbol}{x:,.2f}", "IRR": lambda x: format_rate(x), "Payback": lambda x: "N/A" if pd.isna(x) else f"{x:.2f}", "PI": "{:.2f}"}), use_container_width=True)

with tab4:
    st.markdown("### Two-Factor NPV Sensitivity Analysis")
    st.caption("Change Year 1 revenue and operating costs simultaneously. Growth rates, project life, tax, salvage, discount rate, and depreciation are held constant.")
    revenue_range = st.slider("Revenue variation (%)", 5, 50, 20, step=5)
    cost_range = st.slider("Operating cost variation (%)", 5, 50, 20, step=5)
    revenue_steps = np.linspace(-revenue_range/100, revenue_range/100, 9)
    cost_steps = np.linspace(-cost_range/100, cost_range/100, 9)
    matrix = np.zeros((len(cost_steps), len(revenue_steps)))
    for i, cvar in enumerate(cost_steps):
        for j, rvar in enumerate(revenue_steps):
            res = evaluate(capex, years, revenue_1*(1+rvar), costs_1*(1+cvar), salvage,
                          discount_rate, tax_rate, depreciation, revenue_growth, cost_growth)
            matrix[i, j] = res["NPV"]
    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(matrix, aspect="auto", origin="lower")
    ax.set_xticks(range(len(revenue_steps)), [f"{v:+.0%}" for v in revenue_steps])
    ax.set_yticks(range(len(cost_steps)), [f"{v:+.0%}" for v in cost_steps])
    ax.set_xlabel("Year 1 Revenue Variation"); ax.set_ylabel("Year 1 Operating Cost Variation")
    ax.set_title("NPV Sensitivity Heatmap")
    fig.colorbar(im, ax=ax, label=f"NPV ({symbol})")
    st.pyplot(fig, use_container_width=True); plt.close(fig)
    sensitivity_df = pd.DataFrame(matrix, index=[f"Costs {v:+.0%}" for v in cost_steps], columns=[f"Revenue {v:+.0%}" for v in revenue_steps])
    st.dataframe(sensitivity_df.style.format(lambda x: f"{symbol}{x:,.0f}"), use_container_width=True)
    st.markdown("#### NPV sensitivity to individual variables")
    one_factor = {}
    for label, values in {
        "Revenue": [-20, -10, 0, 10, 20], "Operating Costs": [-20, -10, 0, 10, 20],
        "Discount Rate": [-20, -10, 0, 10, 20], "Initial Investment": [-20, -10, 0, 10, 20]
    }.items():
        npvs = []
        for change in values:
            if label == "Revenue":
                result = evaluate(capex, years, revenue_1*(1+change/100), costs_1, salvage, discount_rate, tax_rate, depreciation, revenue_growth, cost_growth)
            elif label == "Operating Costs":
                result = evaluate(capex, years, revenue_1, costs_1*(1+change/100), salvage, discount_rate, tax_rate, depreciation, revenue_growth, cost_growth)
            elif label == "Discount Rate":
                new_rate = max(-0.90, discount_rate*(1+change/100))
                result = evaluate(capex, years, revenue_1, costs_1, salvage, new_rate, tax_rate, depreciation, revenue_growth, cost_growth)
            else:
                result = evaluate(capex*(1+change/100), years, revenue_1, costs_1, salvage, discount_rate, tax_rate, depreciation, revenue_growth, cost_growth)
            npvs.append(result["NPV"])
        one_factor[label] = (values, npvs)
    fig, ax = plt.subplots(figsize=(10, 5))
    for label, (x, y) in one_factor.items():
        ax.plot(x, y, marker="o", linewidth=2, label=label)
    ax.axhline(0, linestyle="--", linewidth=1)
    chart_style(ax, "One-Factor NPV Sensitivity", "NPV")
    ax.set_xlabel("Assumption Change (%)"); ax.legend(frameon=False)
    st.pyplot(fig, use_container_width=True); plt.close(fig)

with tab5:
    st.markdown("### Investment Break-even & Recovery")
    st.caption("Break-even is shown as the first year cumulative cash flow becomes non-negative; this is not an accounting break-even estimate.")
    p1, p2 = st.columns(2)
    with p1:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        xvals = [0] + list(df["Year"])
        cum = [-capex] + list(df["Cumulative Cash Flow"])
        ax.plot(xvals, cum, marker="o", linewidth=2)
        ax.fill_between(xvals, cum, 0, where=np.array(cum)>=0, alpha=0.15)
        ax.fill_between(xvals, cum, 0, where=np.array(cum)<0, alpha=0.15)
        ax.axhline(0, linestyle="--", linewidth=1)
        if base["Payback"] is not None: ax.axvline(base["Payback"], linestyle=":", label=f"Payback {base['Payback']:.2f} yrs")
        chart_style(ax, "Cumulative Cash Flow & Payback", f"Amount ({symbol})")
        ax.set_xlabel("Year"); ax.legend(frameon=False)
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    with p2:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        discounted_cum = [-capex] + list(df["Cumulative Discounted Cash Flow"])
        ax.plot(xvals, discounted_cum, marker="o", linewidth=2)
        ax.axhline(0, linestyle="--", linewidth=1)
        if base["Discounted Payback"] is not None: ax.axvline(base["Discounted Payback"], linestyle=":", label=f"Discounted payback {base['Discounted Payback']:.2f} yrs")
        chart_style(ax, "Discounted Cumulative Cash Flow", f"Amount ({symbol})")
        ax.set_xlabel("Year"); ax.legend(frameon=False)
        st.pyplot(fig, use_container_width=True); plt.close(fig)
    st.markdown("#### Investment recovery milestones")
    milestones = pd.DataFrame({"Metric": ["Simple Payback", "Discounted Payback", "Project Life", "Initial Investment"],
                             "Value": [f"{base['Payback']:.2f} years" if base["Payback"] is not None else "Not recovered",
                                      f"{base['Discounted Payback']:.2f} years" if base["Discounted Payback"] is not None else "Not recovered",
                                      f"{years} years", money(capex, symbol)]})
    st.dataframe(milestones, hide_index=True, use_container_width=True)


with tab6:
    st.markdown("### Detailed Financial Data")
    st.dataframe(df, use_container_width=True)
    st.download_button("Download cash-flow data CSV", df.to_csv(index=False).encode("utf-8"), "project_cashflow_data.csv", "text/csv")
    st.markdown("### Interpretation Guide")
    st.markdown("- **NPV > 0:** project is expected to create value at the selected discount rate.\n- **IRR > discount rate:** project return exceeds the hurdle rate.\n- **PI > 1:** discounted benefits exceed the initial investment.\n- **Shorter payback:** faster recovery, but ignores value after payback.\n- Scenario and sensitivity outputs are exploratory; they are not forecasts.")
    st.markdown("### Optional GenAI Investment Advisor")
    st.caption("If you have an OpenAI API key, the app can generate a managerial interpretation of the entered assumptions and results.")
    api_key = st.text_input("OpenAI API key (optional)", type="password", help="Alternatively, configure OPENAI_API_KEY in Streamlit secrets.")
    if st.button("Generate AI Investment Assessment"):
        key = api_key or st.secrets.get("OPENAI_API_KEY", "")
        if not key:
            st.error("Please enter an API key or set OPENAI_API_KEY in Streamlit secrets.")
        else:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=key)
                prompt = ("Act as a cautious financial decision-support analyst. Interpret the following project metrics and assumptions. "
                          "Explain value creation, return, recovery, risks, and what additional diligence is required. Do not make guarantees.\n\n"
                          f"Initial investment: {capex}; years: {years}; year-1 revenue: {revenue_1}; year-1 costs: {costs_1}; "
                          f"discount rate: {discount_rate:.2%}; tax rate: {tax_rate:.2%}; revenue growth: {revenue_growth:.2%}; "
                          f"cost growth: {cost_growth:.2%}; NPV: {base['NPV']:.2f}; IRR: {base['IRR']}; PI: {base['PI']:.2f}; "
                          f"payback: {base['Payback']}; discounted payback: {base['Discounted Payback']}.\n")
                with st.spinner("Generating assessment..."):
                    response = client.chat.completions.create(model="gpt-4o-mini", messages=[{"role":"user", "content":prompt}], temperature=0.3)
                st.markdown(response.choices[0].message.content)
            except Exception as e:
                st.error(f"Advisor request failed: {e}")

st.divider()
st.caption("Educational decision-support tool only. Results depend on user-entered assumptions and simplified cash-flow/tax conventions; they are not investment advice.")
