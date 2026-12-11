import streamlit as st
import altair as alt
import pandas as pd
from companies import selected_data

st.set_page_config(layout="wide")
st.title("Equity & Credit Valuation Model")

# company = st.selectbox("Select Company", list(companies.keys()))
# selected_data = companies[company]

left, right = st.columns([1, 2])

with left:
    with st.container(border=True):
        st.subheader("Model Assumptions")

        with st.expander("Growth & Forecast"):
            revenue = st.number_input("Current revenue ($M)", min_value= 0.01, value= selected_data["revenue"])
            growth_rate =st.number_input("Annual revenue growth (%)", min_value= -99.99, value= selected_data["growth_rate"]) / 100
            term_growth = st.number_input("Terminal growth rate: (%)", min_value= -99.99, value= selected_data["term_growth"]) / 100
            years = st.number_input("Forecast period in years: ", min_value= 1, value= selected_data["years"], step= 1)

        with st.expander("Operating Assumptions"):
            ebit_margin = st.number_input("EBIT margin: (%)", value= selected_data["ebit_margin"]) / 100
            capex_rate = st.number_input("CAPEX percentage of revenue: (%)", min_value= 0.00, value= selected_data["capex_rate"]) / 100
            da_rate = st.number_input("D&A percentage of revenue: (%)", min_value= 0.00, value = selected_data["da_rate"]) / 100
            tax_rate = st.number_input("Tax Rate: (%)", min_value= 0.00, max_value= 100.00, value= selected_data["tax_rate"]) / 100
            nwc_rate = st.number_input("NWC percentage of revenue: (%)", value= selected_data["nwc_rate"]) / 100

        with st.expander("Capital Structure"):
            cash = st.number_input("Cash and cash equivalents: ($M)", min_value=0.00, value= selected_data["cash"])
            debt = st.number_input("Total debt: ($M)", min_value= 0.00, value= selected_data["debt"])
            shares = st.number_input("Shares outstanding: (M)", min_value= 1, value= selected_data["shares"])
            market_price = st.number_input("Market Price per Share ($)", min_value=0.01, value=selected_data["market_price"])

        with st.expander("Cost of Capital"):
            wacc = st.number_input("WACC: (%)", min_value= 0.01, value= selected_data["wacc"]) / 100

        with st.expander("Credit Risk Inputs"):
            int_expense = st.number_input("Annual Interest Expense: ($M)", min_value=0.00, value= selected_data["interest_expense"])
            curr_assets = st.number_input("Current Assets: ($M)", min_value=0.00, value= selected_data["current_assets"])
            curr_liab = st.number_input("Current Liabilities: ($M)", min_value=0.00, value= selected_data["current_liabilities"])

        if term_growth >= wacc:
            st.error("WACC must be greater than terminal growth rate")
            st.stop()

    with st.container(border=True):
        st.subheader("Financial Overview")

        ebit = revenue * ebit_margin
        ebitda = revenue * (ebit_margin + da_rate)
        net_debt = debt - cash
        if ebitda > 0:
            gross_lev = debt / ebitda
            net_lev = net_debt / ebitda
        else:
            gross_lev = None
            net_lev = None

        st.caption("All monetary figures in millions")

        st.markdown(f"**Revenue:** ${revenue:,.2f}")
        st.markdown(f"**EBIT:** ${ebit:,.2f}")
        st.markdown(f"**EBITDA:** ${ebitda:,.2f}")
        st.markdown(f"**Net Debt:** ${net_debt:,.2f}")

        st.markdown(
            f"**Gross Leverage:** {gross_lev:.2f}x"
            if gross_lev is not None else "**Gross Leverage:** N/M"
        )

        st.markdown(
            f"**Net Leverage:** {net_lev:.2f}x"
            if net_lev is not None else "**Net Leverage:** N/M"
        )


def calculate_valuation(wacc, term_growth):
    projected_revenues = []

    for i in range(1, years + 1):
        projected_revenues.append(revenue * (1 + growth_rate) ** i)

    projected_ebit = []

    for i in projected_revenues:
        projected_ebit.append(i * ebit_margin)

    projected_nopat = []

    for s in projected_ebit:
        projected_nopat.append(s * (1 - tax_rate))

    projected_capex = []

    for f in projected_revenues:
        projected_capex.append(f * capex_rate)

    projected_da = []

    for x in projected_revenues:
        projected_da.append(x * da_rate)

    projected_nwc = [revenue * nwc_rate]

    for a in projected_revenues:
        projected_nwc.append(a * nwc_rate)

    delta_nwc = []

    for g in range(1, len(projected_nwc)):
        delta_nwc.append(projected_nwc[g] - projected_nwc[g - 1])

    fcff = []

    for k in range(len(projected_nopat)):
        fcff.append(projected_nopat[k] + projected_da[k] - projected_capex[k] - delta_nwc[k])

    discounted_fcff = []

    for t in range(len(fcff)):
        discounted_fcff.append(fcff[t] / ((1 + wacc) ** (t + 1)))

    terminal_value = (fcff[-1] * (1 + term_growth)) / (wacc - term_growth)
    pv_terminal_value = terminal_value / ((1 + wacc) ** len(fcff))
    ev = sum(discounted_fcff) + pv_terminal_value
    equity_value = ev + cash - debt
    intrinsic_val = equity_value / shares
    return intrinsic_val, fcff, ev

market_cap = market_price * shares
total_capital = debt + market_cap

debt_weight = debt / total_capital
equity_weight = market_cap / total_capital

if int_expense > 0:
    int_coverage = ebit / int_expense
else:
    int_coverage = None
if curr_liab > 0:
    current_ratio = curr_assets / curr_liab
else:
    current_ration = None

ebitda_margin = ebitda / revenue


with right:
    intrinsic_val, projected_fcff, enterprise_value = calculate_valuation(wacc, term_growth)

    with st.container(border=True):
        equity_tab, credit_tab = st.tabs(
            ["Equity Analysis", "Credit Analysis"]
        )
        with equity_tab:
            metric1, metric2 = st.columns(2)

            with metric1:
                st.metric(
                    "Intrinsic Value per Share",
                    f"${intrinsic_val:,.2f}",
                    border=True
                )

            with metric2:
                st.metric(
                    "Enterprise Value",
                    f"${enterprise_value:,.2f}M",
                    border=True
                )

            wacc_range = []
            growth_range = []

            for m in range(-2, 3):
                wacc_range.append((m * 0.01) + wacc)
                growth_range.append((m * 0.01) + term_growth)

            sensitivity_matrix = []

            for x in wacc_range:
                row = []
                for y in growth_range:
                    if x <= y or x <= 0 or y <= -1:
                        row.append(None)
                    else:
                        row.append(calculate_valuation(x, y)[0])

                sensitivity_matrix.append(row)

            df = pd.DataFrame(
                sensitivity_matrix,
                index=wacc_range,
                columns=growth_range
            )

            fcff_df = pd.DataFrame({
                "Year": range(1, years + 1),
                "FCFF": projected_fcff
            })

            df.index = [f"{x:.2%}" for x in wacc_range]
            df.columns = [f"{y:.2%}" for y in growth_range]


            st.subheader("Valuation Sensitivity Analysis")
            st.dataframe(
                df.style.format("${:,.2f}", na_rep="N/A")
                .background_gradient(cmap="RdYlGn", axis=None)
            )
            st.caption("Rows: WACC | Columns: Terminal Growth Rate")


            st.subheader("Projected Free Cash Flow")
            st.caption("Annual FCFF ($ millions)")
            chart = alt.Chart(fcff_df).mark_bar().encode(
            x=alt.X("Year:O", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("FCFF:Q", axis=alt.Axis(format="$,.0f"),
                    title="FCFF ($ Millions)")
            )

            st.altair_chart(chart, use_container_width=True)

        with credit_tab:
            st.subheader("Credit Risk Analysis")

            capital_df = pd.DataFrame({
            "Source": ["Debt", "Equity"],
            "Weight": [debt_weight, equity_weight]
            })

            st.subheader("Capital Structure")

            capital_chart = alt.Chart(capital_df).mark_bar(
                size=50,
                orient="horizontal",
            ).encode(x=alt.X(
                "Weight:Q",
                stack="zero",
                axis=alt.Axis(format="%"),
                scale=alt.Scale(domain=[0, 1]),
                title=None
            ),
            color=alt.Color(
            "Source:N",
            scale=alt.Scale(
                domain=["Debt", "Equity"],
                range=["#527FA5", "#459B83"]
            ),
            legend=alt.Legend(
                orient="top",
                title=None
            )
            ),
            tooltip=[
                "Source:N",
                alt.Tooltip("Weight:Q", format=".2%")
            ]
            ).properties(height=70)

            st.altair_chart(capital_chart, use_container_width=True)
            st.caption(
            f"Debt: {debt_weight:.2%} | Equity: {equity_weight:.2%}"
            )

            if debt > 0:
                fcff_debt = projected_fcff[0] / debt
            else:
                fcff_debt = None

            st.divider()
            st.subheader("Credit Risk Metrics")

            credit1, credit2, credit3 = st.columns(3)

            with credit1:
                st.metric(
                "Gross Leverage",
                f"{gross_lev:.2f}x" if gross_lev is not None else "N/M"
            )

                st.metric(
                "Net Leverage",
                f"{net_lev:.2f}x" if net_lev is not None else "N/M"
            )

            with credit2:

                st.metric(
                "Interest Coverage",
                f"{int_coverage:.2f}x" if int_coverage is not None else "N/M"
            )

                st.metric(
                "EBITDA Margin",
                f"{ebitda_margin:.2f}%"
            )

            with credit3:

                st.metric(
                "Current Ratio",
                f"{current_ratio:.2f}x" if int_coverage is not None else "N/M"
            )

                st.metric(
                "FCFF / Debt (Year 1)",
                f"{fcff_debt:.2%}" if fcff_debt is not None else "N/M"
            )

