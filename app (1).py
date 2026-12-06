import streamlit as st
import altair as alt
import pandas as pd

st.set_page_config(layout="wide")

st.title("Equity Valuation Model")

left, right = st.columns([1, 2])
with left:
    with st.container(border=True):
        st.subheader("Model Assumptions")
        input1, input2 = st.columns(2)

        with input1:
            revenue = st.number_input("Current revenue ($M)", min_value= 0.01, value= 1000.00)
            growth_rate =st.number_input("Annual revenue growth (%)", min_value= -99.99, value= 10.00) / 100
            ebit_margin = st.number_input("EBIT margin: (%)", value= 20.00) / 100
            wacc = st.number_input("WACC: (%)", min_value= 0.01, value= 10.00) / 100
            term_growth = st.number_input("Terminal growth rate: (%)", min_value= -99.99, value= 3.00) / 100
            if term_growth >= wacc:
                st.error("WACC must be greater than terminal growth rate")
                st.stop()
            capex_rate = st.number_input("CAPEX percentage of revenue: (%)", min_value= 0.00, value= 5.00) / 100
            da_rate = st.number_input("D&A percentage of revenue: (%)", min_value= 0.00, value = 3.00) / 100
        with input2:
            tax_rate = st.number_input("Tax Rate: (%)", min_value= 0.00, max_value= 100.00, value= 25.00) / 100
            nwc_rate = st.number_input("NWC percentage of revenue: (%)", value= 10.00) / 100
            years = st.number_input("Forecast period in years: ", min_value= 1, value= 5, step= 1)
            cash = st.number_input("Cash and cash equivalents: ($M)", min_value=0.00, value= 100.00)
            debt = st.number_input("Total debt: ($M)", min_value= 0.00, value= 200.00)
            shares = st.number_input("Shares outstanding: (M)", min_value= 1, value= 50)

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

with right:
    intrinsic_val, projected_fcff, enterprise_value = calculate_valuation(wacc, term_growth)

with right:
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

with right:
    st.subheader("Valuation Sensitivity Analysis")
    st.dataframe(
        df.style.format("${:,.2f}", na_rep="N/A")
        .background_gradient(cmap="RdYlGn", axis=None)
    )
    st.caption("Rows: WACC | Columns: Terminal Growth Rate")

with right:
    st.subheader("Projected Free Cash Flow")
    st.caption("Annual FCFF ($ millions)")
    chart = alt.Chart(fcff_df).mark_bar().encode(
    x=alt.X("Year:O", axis=alt.Axis(labelAngle=0)),
    y=alt.Y("FCFF:Q", axis=alt.Axis(format="$,.0f"),
            title="FCFF ($ Millions)")
    )

    st.altair_chart(chart, use_container_width=True)
