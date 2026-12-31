import streamlit as st
import altair as alt
import pandas as pd
from companies import companies
from credit_rating import calculate_credit_score, apply_rating_caps, assign_credit_rating, credit_spreads
import yfinance as yf
from reverse_dcf import bisection_search

def manual_price_override():
    st.session_state["price_date"] = None
    st.session_state["manual_override"] = True

@st.cache_data(ttl=86400)
def get_market_price(ticker):
    try:
        stock = yf.Ticker(ticker)

        history = stock.history(
            period="5d",
            interval="1d",
            auto_adjust=False
        )

        prices = history["Close"].dropna()

        latest_price = prices.iloc[-1]
        price_date = prices.index[-1].strftime("%b %d, %Y")

        return round(float(latest_price), 2), price_date

    except Exception:
        return None, None

def reset_defaults():
    company_defaults = companies[
        st.session_state["selected_company"]
    ]

    st.session_state["manual_override"] = False

    for key in company_defaults:
        if key != "ticker":
            st.session_state[key] = company_defaults[key]

    ticker = company_defaults["ticker"]

    st.session_state["price_date"] = None

    if ticker is not None:
        latest_price, price_date = get_market_price(ticker)

        if latest_price is not None:
            st.session_state["market_price"] = latest_price
            st.session_state["price_date"] = price_date

st.set_page_config(layout="wide")

st.title("Equity & Credit Valuation Model")

selected_company = st.selectbox(
    "Select Company",
    options=list(companies.keys()),
    key="selected_company",
    on_change=reset_defaults
)

selected_data = companies[selected_company]

if "market_price" not in st.session_state:
    ticker = selected_data["ticker"]

    latest_price, price_date = (
        get_market_price(ticker)
        if ticker is not None
        else (None, None)
    )

    st.session_state["market_price"] = (
        latest_price
        if latest_price is not None
        else selected_data["market_price"]
    )

    st.session_state["price_date"] = price_date

left, right = st.columns([1, 2])

with left:
    with st.container(border=True):
        st.subheader("Model Assumptions")

        st.button("Reset to Defaults", on_click=reset_defaults)

        with st.expander("Growth & Forecast"):
            revenue = st.number_input("Current revenue ($M)", min_value= 0.01, value= selected_data["revenue"], key="revenue")
            growth_rate =st.number_input("Starting annual revenue growth (%)", min_value= -99.99, value= selected_data["growth_rate"], key="growth_rate") / 100
            target_growth_rate =st.number_input("Target annual revenue growth (%)", min_value= -99.99, value= selected_data["target_growth_rate"], key="target_growth_rate") / 100
            term_growth = st.number_input("Terminal growth rate: (%)", min_value= -99.99, value= selected_data["term_growth"], key="term_growth") / 100
            years = st.number_input("Forecast period in years: ", min_value= 1, value= selected_data["years"], step= 1, key="years")

        with st.expander("Operating Assumptions"):
            ebit_margin = st.number_input("Starting EBIT margin: (%)", value= selected_data["ebit_margin"], key="ebit_margin") / 100
            target_ebit_margin = st.number_input("Target EBIT Margin (%)", value= selected_data["target_ebit_margin"], key="target_ebit_margin") / 100
            capex_rate = st.number_input("Starting CAPEX percentage of revenue: (%)", min_value= 0.00, value= selected_data["capex_rate"], key="capex_rate") / 100
            target_capex_rate = st.number_input("Target CapEx Rate (%)", min_value=0.00, value=selected_data["target_capex_rate"], key="target_capex_rate") / 100
            da_rate = st.number_input("Starting D&A percentage of revenue: (%)", min_value= 0.00, value = selected_data["da_rate"], key="da_rate") / 100
            target_da_rate = st.number_input("Target D&A Rate (%)", min_value=0.00, value=selected_data["target_da_rate"], key="target_da_rate") / 100
            tax_rate = st.number_input("Tax Rate: (%)", min_value= 0.00, max_value= 100.00, value= selected_data["tax_rate"], key="tax_rate") / 100
            nwc_rate = st.number_input("NWC percentage of revenue: (%)", value= selected_data["nwc_rate"], key="nwc_rate") / 100
            term_roic = st.number_input("Terminal ROIC (%)", min_value=0.01, value= selected_data["term_roic"], key="term_roic") / 100

        with st.expander("Capital Structure"):
            cash = st.number_input("Cash and cash equivalents: ($M)", min_value=0.00, value= selected_data["cash"], key="cash")
            debt = st.number_input("Total debt: ($M)", min_value= 0.00, value= selected_data["debt"], key="debt")
            shares = st.number_input("Shares outstanding: (M)", min_value= 1, value= selected_data["shares"], key="shares")

        with st.expander("Credit Risk Inputs"):
            int_expense = st.number_input("Annual Interest Expense: ($M)", min_value=0.00, value= selected_data["interest_expense"], key="interest_expense")
            curr_assets = st.number_input("Current Assets: ($M)", min_value=0.00, value= selected_data["current_assets"], key="current_assets")
            curr_liab = st.number_input("Current Liabilities: ($M)", min_value=0.00, value= selected_data["current_liabilities"], key="current_liabilities")
            nonop_assets = st.number_input("Other Nonoperating Assets ($M)", min_value=0.00, value=selected_data["nonop_assets"], step=100.00, key="nonop_assets")
            nci = st.number_input("Noncontrolling Interests ($M)", min_value=0.00, value=selected_data["nci"], step=100.00, key="nci")

        with st.expander("Cost of Capital Inputs"):
            rfr = st.number_input("Risk-free rate: (%)", min_value= 0.01, value= selected_data["rfr"], key="rfr") / 100
            equity_riskpre = st.number_input("Equity risk premium (%)", min_value= 0.00, value=selected_data["equity_riskpre"], key="equity_riskpre") / 100
            unlev_equitybe = st.number_input("Un-levered equity beta ()", min_value= 0.00, value=selected_data["unlev_equitybe"], key="unlev_equitybe")

        with st.container(border=True):
            st.markdown("**Market Data**")

            market_price = st.number_input(
            "Market Share Price ($)",
            min_value=0.01,
            key="market_price",
            on_change=manual_price_override
)

            if st.session_state.get("manual_override", False):
                st.caption("Source: Manual Price Override")

            elif selected_data["ticker"] is None:
                st.caption("Source: Hypothetical Assumption")

            elif st.session_state.get("price_date") is not None:
                st.caption(
                    f"Source: Yahoo Finance | "
                    f"{st.session_state['price_date']}"
                )

            else:
                st.caption("Source: Historical Preset")

market_cap = market_price * shares
total_equity = market_cap + nci
total_capital = debt + total_equity
debt_weight = debt / total_capital
equity_weight = total_equity / total_capital

ebit = revenue * ebit_margin
ebitda = revenue * (ebit_margin + da_rate)
ebitda_margin = ebitda / revenue
net_debt = debt - cash

if ebitda > 0:
    gross_lev = debt / ebitda
    net_lev = net_debt / ebitda
else:
    gross_lev = None
    net_lev = None

if int_expense > 0:
    int_coverage = ebit / int_expense
else:
    int_coverage = None

if curr_liab > 0:
    current_ratio = curr_assets / curr_liab
else:
    current_ratio = None

if debt > 0 and int_expense == 0:
    st.error("Interest expense must be positive when outstanding debt exists.")
    st.stop()

if curr_assets == 0 and curr_liab == 0:
    st.error("Current assets and current liabilities cannot both be zero.")
    st.stop()

def get_fcff(revenue, growth_rate, target_growth_rate, target_ebit_margin):

    if years == 1:
        growth_adjustment = 0
    else:
        growth_adjustment = (target_growth_rate - growth_rate) / (years - 1)

    projected_growth_rates = []

    for t in range(years):
        projected_growth_rates.append(
            growth_rate + growth_adjustment * t
        )

    projected_revenues = [revenue]

    for i in range(years):
        projected_revenues.append(projected_revenues[-1] * (1 + projected_growth_rates[i]))

    projected_revenues = projected_revenues[1:]

    margin_adjustment = (target_ebit_margin - ebit_margin) / years

    projected_margins = []

    for t in range(1, years + 1):
        projected_margins.append(
            ebit_margin + margin_adjustment * t
        )

    projected_ebit = []

    for i in range(years):
        projected_ebit.append(projected_revenues[i] * projected_margins[i])

    projected_nopat = []

    for s in projected_ebit:
        projected_nopat.append(s * (1 - tax_rate))

    capex_adjustment = (target_capex_rate - capex_rate) / years

    projected_capex_rates = []

    for t in range(1, years + 1):
        projected_capex_rates.append(
            capex_rate + capex_adjustment * t
        )

    projected_capex = []

    for i in range(years):
        projected_capex.append(projected_revenues[i] * projected_capex_rates[i])

    da_adjustment = (target_da_rate - da_rate) / years

    projected_da_rates = []

    for t in range(1, years + 1):
        projected_da_rates.append(
            da_rate + da_adjustment * t
        )

    projected_da = []

    for i in range(years):
        projected_da.append(projected_revenues[i] * projected_da_rates[i])

    projected_nwc = [revenue * nwc_rate]

    for a in projected_revenues:
        projected_nwc.append(a * nwc_rate)

    delta_nwc = []

    for g in range(1, len(projected_nwc)):
        delta_nwc.append(projected_nwc[g] - projected_nwc[g - 1])

    fcff = []

    for k in range(len(projected_nopat)):
        fcff.append(projected_nopat[k] + projected_da[k] - projected_capex[k] - delta_nwc[k])

    return fcff, projected_revenues

fcff, projected_revenues = get_fcff(revenue, growth_rate, target_growth_rate, target_ebit_margin)

if debt > 0:
    fcff_debt = fcff[0] / debt
else:
    fcff_debt = None

raw_credit_score = calculate_credit_score(int_coverage, fcff_debt, net_lev, current_ratio, ebitda_margin)
adjusted_credit_score = apply_rating_caps(raw_credit_score, int_coverage, ebitda, debt, net_lev)
credit_rating = assign_credit_rating(adjusted_credit_score)
credit_spread = credit_spreads[credit_rating]

lev_equitybe = unlev_equitybe * (1 + (1 - tax_rate) * (debt / total_equity))

capm = rfr + (equity_riskpre * lev_equitybe)
pretax_costdebt = rfr + credit_spread
wacc = (equity_weight * capm) + (debt_weight * (pretax_costdebt * (1 - tax_rate)))


def calculate_valuation(wacc, term_growth, fcff, projected_revenues, target_ebit_margin, term_roic):

    if term_growth >= wacc:
        return None, None

    discounted_fcff = []

    for t in range(len(fcff)):
        discounted_fcff.append(fcff[t] / ((1 + wacc) ** (t + 1)))

    terminal_revenue = projected_revenues[-1] * (1 + term_growth)
    terminal_nopat = terminal_revenue * target_ebit_margin * (1 - tax_rate)
    terminal_reinvestment_rate = term_growth / term_roic
    terminal_fcff = terminal_nopat * (1 - terminal_reinvestment_rate)
    terminal_value = terminal_fcff / (wacc - term_growth)

    pv_terminal_value = terminal_value / ((1 + wacc) ** len(fcff))
    ev = sum(discounted_fcff) + pv_terminal_value
    equity_value = ev + cash + nonop_assets - debt - nci
    intrinsic_val = max(0, equity_value / shares)
    return intrinsic_val, ev

def valuation_at_wacc(test_wacc):

    intrinsic_value, _ = calculate_valuation(test_wacc, term_growth, fcff, projected_revenues, target_ebit_margin, term_roic)
    return intrinsic_value

implied_wacc, implied_value = bisection_search(
    valuation_at_wacc,
    term_growth + 0.0001,
    0.30,
    market_price
)
if term_growth < wacc:
    def valuation_at_growth(test_growth):

        test_fcff, test_projected_revenues = get_fcff(revenue, test_growth, target_growth_rate, target_ebit_margin)

        intrinsic_value, _ = calculate_valuation(wacc, term_growth, test_fcff, test_projected_revenues, target_ebit_margin, term_roic)

        return intrinsic_value

    implied_growth, implied_growth_value = bisection_search(valuation_at_growth, -0.20, 1.00, market_price)

    def valuation_at_target_growth(test_target_growth):

        if years < 2:
            return None
        else:
            test_fcff, test_projected_revenues = get_fcff(revenue, growth_rate, test_target_growth, target_ebit_margin)

            intrinsic_value, _ = calculate_valuation(wacc, term_growth, test_fcff, test_projected_revenues, target_ebit_margin, term_roic)

            return intrinsic_value

    implied_target_growth, implied_targetgrowth_value = bisection_search(valuation_at_target_growth, -0.20, 1.00, market_price)

    def valuation_at_target_margin(test_target_margin):

        test_fcff, test_projected_revenues = get_fcff(revenue, growth_rate, target_growth_rate, test_target_margin)

        intrinsic_value, _ = calculate_valuation(wacc, term_growth, test_fcff, test_projected_revenues, test_target_margin, term_roic)

        return intrinsic_value

    implied_target_margin, implied_targetmargin_value = bisection_search(valuation_at_target_margin, -0.20, 1.50, market_price)


with left:
    with st.container(border=True):
        st.subheader("Financial Overview")

        st.caption("All monetary figures in millions")

        st.markdown(f"**Revenue:** ${revenue:,.2f}")
        st.markdown(f"**EBIT:** ${ebit:,.2f}")
        st.markdown(f"**EBITDA:** ${ebitda:,.2f}")
        st.markdown(f"**Net Debt:** ${net_debt:,.2f}")
        st.markdown(f"**Calculated WACC:** {wacc:.2%}")

        st.markdown(
            f"**Gross Leverage:** {gross_lev:.2f}x"
            if gross_lev is not None else "**Gross Leverage:** N/M"
        )

        st.markdown(
            f"**Net Leverage:** {net_lev:.2f}x"
            if net_lev is not None else "**Net Leverage:** N/M"
        )

with right:

    intrinsic_val, enterprise_value = calculate_valuation(wacc, term_growth, fcff, projected_revenues, target_ebit_margin, term_roic)

    with st.container(border=True):
        equity_tab, credit_tab, reverse_tab, about_tab = st.tabs(
            ["Equity Analysis", "Credit Analysis", "Reverse DCF", "About & Methodology"]
        )

        with equity_tab:
            if term_growth >= wacc:
                st.error("WACC must be greater than terminal growth rate.")
            else:
                intrinsic_val, enterprise_value = calculate_valuation(wacc, term_growth, fcff, projected_revenues, target_ebit_margin, term_roic)

                if enterprise_value < 0:
                    st.warning(
                        "Negative enterprise value indicates that projected "
                        "operations consume economic value. Review the "
                        "operating and terminal value assumptions."
                    )

                metric1, metric2 = st.columns(2)

                valuation_diff = (intrinsic_val / market_price) - 1

                with metric1:
                    color = "#65c5a5" if valuation_diff >= 0 else "#ff6464"
                    arrow = "↑" if valuation_diff >= 0 else "↓"

                    st.markdown(f"""
                    <div style="border: 1px solid #444;
                                border-radius: 8px;
                                padding: 16px;">
                        <div style="font-size: 14px;">
                            Intrinsic Value per Share
                        </div>
                        <div style="display: flex;
                                    align-items: center;
                                    gap: 12px;
                                    margin-top: 8px;">
                            <span style="font-size: 36px;">
                                ${intrinsic_val:,.2f}
                            </span>
                            <span style="color: {color};
                                        font-size: 16px;">
                                {arrow} {abs(valuation_diff):.2%}
                            </span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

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
                            row.append(calculate_valuation(x, y, fcff, projected_revenues, target_ebit_margin, term_roic)[0])

                    sensitivity_matrix.append(row)

                df = pd.DataFrame(
                    sensitivity_matrix,
                    index=wacc_range,
                    columns=growth_range
                )

                fcff_df = pd.DataFrame({
                    "Year": range(1, years + 1),
                    "FCFF": fcff
                })

                df.index = [f"{x:.2%}" for x in wacc_range]
                df.columns = [f"{y:.2%}" for y in growth_range]


                st.subheader("Valuation Sensitivity Analysis")
                st.dataframe(
                    df.style.format("${:,.2f}", na_rep="N/A")
                    .background_gradient(
                        cmap="RdYlGn",
                        axis=None,
                        vmin=market_price * 0.50,
                        vmax=market_price * 1.50
                    )
                )
                st.caption("Rows: WACC | Columns: Terminal Growth Rate")
                st.caption("Color scale: 50% downside to 50% upside relative to market price.")


                st.subheader("Projected Free Cash Flow")
                st.caption("Annual FCFF ($ millions)")
                chart = alt.Chart(fcff_df).mark_bar().encode(
                x=alt.X("Year:O", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("FCFF:Q", axis=alt.Axis(format="$,.0f"),
                        title="FCFF ($ Millions)")
                )

                st.altair_chart(chart, use_container_width=True)

        with credit_tab:

            if term_growth >= wacc:
                st.warning(
                "Terminal growth must be below WACC. "
                "Credit analysis remains available.")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Synthetic Credit Rating", credit_rating)

            with col2:
                st.metric("Adjusted Credit Score", f"{adjusted_credit_score:.2f}/7")

            with col3:
                st.metric("Credit Spread", f"{credit_spread * 10000:.0f} bps")

            st.markdown(
            "<hr style='margin: 8px 0; border: none; border-top: 1px solid #444;'>",
            unsafe_allow_html=True
            )

            capital_df = pd.DataFrame({
            "Source": ["Debt", "Equity"],
            "Weight": [debt_weight, equity_weight]
            })

            st.markdown("Capital Structure")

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
            ).properties(height=80)

            st.altair_chart(capital_chart, use_container_width=True)
            st.caption(
            f"Debt: {debt_weight:.2%} | Equity: {equity_weight:.2%}"
            )

            st.markdown(
            "<hr style='margin: 8px 0; border: none; border-top: 1px solid #444;'>",
            unsafe_allow_html=True
            )
            st.markdown("Credit Risk Metrics")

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
                f"{ebitda_margin:.2%}"
            )

            with credit3:

                st.metric(
                "Current Ratio",
                f"{current_ratio:.2f}x" if current_ratio is not None else "N/M"
            )

                st.metric(
                "FCFF / Debt (Year 1)",
                f"{fcff_debt:.2%}" if fcff_debt is not None else "N/M"
            )
        with reverse_tab:

            st.subheader("Reverse DCF Analysis")

            if term_growth >= wacc:
                st.error("WACC must be greater than terminal growth rate "
                "to perform reverse DCF analysis.")
            else:
                st.subheader("Reverse DCF Analysis")

                col1, col2, col3 = st.columns(3)

                col1.metric("Market Price", f"${market_price:,.2f}")

                col2.metric("Intrinsic Value", f"${intrinsic_val:,.2f}")

                upside_downside = intrinsic_val / market_price - 1

                color = (
                    "#459B83" if upside_downside > 0
                    else "#E05252" if upside_downside < 0
                    else "#9CA3AF"
                )

                col3.markdown(
                    f"""
                    <div style="font-size: 14px;">Upside / Downside</div>
                    <div style="font-size: 32px; color: {color};">
                        {upside_downside:+.2%}
                    </div>
                    """,
                    unsafe_allow_html=True)

                implied_cost_equity = None
                implied_lev_beta = None
                implied_unlev_beta = None

                if implied_wacc is not None and equity_weight > 0:
                    implied_cost_equity = (
                        implied_wacc
                        - debt_weight * pretax_costdebt * (1 - tax_rate)
                    ) / equity_weight

                    if equity_riskpre != 0:
                        implied_lev_beta = (
                            implied_cost_equity - rfr
                        ) / equity_riskpre

                        if total_equity > 0:
                            implied_unlev_beta = implied_lev_beta / (
                                1 + (1 - tax_rate) * (debt / total_equity)
                            )

                reverse_df = pd.DataFrame({
                    "Assumption": [
                        "WACC",
                        "Cost of Equity",
                        "Levered Beta",
                        "Unlevered Beta",
                        "Starting Revenue Growth",
                        "Target Revenue Growth",
                        "Target EBIT Margin"
                    ],
                    "Base Case": [
                        f"{wacc:.2%}",
                        f"{capm:.2%}",
                        f"{lev_equitybe:.2f}",
                        f"{unlev_equitybe:.2f}",
                        f"{growth_rate:.2%}",
                        f"{target_growth_rate:.2%}",
                        f"{target_ebit_margin:.2%}"
                    ],
                    "Market-Implied": [
                        f"{implied_wacc:.2%}" if implied_wacc is not None else "N/A",
                        f"{implied_cost_equity:.2%}" if implied_cost_equity is not None else "N/A",
                        f"{implied_lev_beta:.2f}" if implied_lev_beta is not None else "N/A",
                        f"{implied_unlev_beta:.2f}" if implied_unlev_beta is not None else "N/A",
                        f"{implied_growth:.2%}" if implied_growth is not None else "N/A",
                        f"{implied_target_growth:.2%}" if implied_target_growth is not None else "N/A",
                        f"{implied_target_margin:.2%}" if implied_target_margin is not None else "N/A"
                    ],
                    "Difference": [
                        f"{(implied_wacc - wacc) * 100:+.2f} pp" if implied_wacc is not None else "N/A",
                        f"{(implied_cost_equity - capm) * 100:+.2f} pp" if implied_cost_equity is not None else "N/A",
                        f"{implied_lev_beta - lev_equitybe:+.2f}" if implied_lev_beta is not None else "N/A",
                        f"{implied_unlev_beta - unlev_equitybe:+.2f}" if implied_unlev_beta is not None else "N/A",
                        f"{(implied_growth - growth_rate) * 100:+.2f} pp" if implied_growth is not None else "N/A",
                        f"{(implied_target_growth - target_growth_rate) * 100:+.2f} pp" if implied_target_growth is not None else "N/A",
                        f"{(implied_target_margin - target_ebit_margin) * 100:+.2f} pp" if implied_target_margin is not None else "N/A"
                    ]

                })

                st.dataframe(
                    reverse_df,
                    hide_index=True,
                    use_container_width=True
                )

                st.caption(
                    "Each implied assumption is solved independently, "
                    "holding all other independent assumptions constant. "
                    "N/A indicates that a result could not be determined."
                )


        with about_tab:
            st.header("About the Model")

            st.write("""
            This application integrates discounted cash flow valuation,
            corporate credit risk analysis, and reverse DCF analysis
            to evaluate intrinsic equity value, financial health,
            and market-implied expectations.

            Users can modify financial and operating assumptions
            to assess their impact on company valuation, creditworthiness,
            and the cost of capital, while identifying the assumptions
            required to justify prevailing market prices.
            """)

            st.divider()

            st.subheader("Valuation Methodology")

            st.markdown("""
            The equity analysis estimates intrinsic value per share
            using a discounted free cash flow to the firm (FCFF) model.

            - **Revenue Forecasting:** Revenue growth gradually
            transitions from an initial growth rate to a target rate
            over the explicit forecast period.

            - **Operating Performance:** EBIT margins, capital expenditure,
            and depreciation rates transition toward user-defined
            target assumptions.

            - **Free Cash Flow:** Projected FCFF incorporates after-tax
            operating income, capital expenditure, depreciation,
            and changes in operating working capital.

            - **Cost of Capital:** Projected cash flows are discounted
            using a dynamically calculated WACC, incorporating CAPM,
            capital structure weights, and a credit-adjusted cost of debt.

            - **Terminal Value:** Long-term cash flows incorporate
            sustainable growth and reinvestment requirements
            derived from terminal ROIC.

            - **Intrinsic Equity Value:** Enterprise value is adjusted
            for cash, non-operating assets, debt, and non-controlling
            interests to determine intrinsic value per share.

            - **Valuation Sensitivity:** Alternative WACC and terminal
            growth assumptions illustrate the sensitivity of intrinsic
            value to changes in key valuation inputs.
                        """)

            st.divider()

            st.subheader("Credit Risk Methodology")

            st.write("""
            The credit risk model assigns a synthetic credit rating
            using a weighted assessment of debt servicing capacity,
            leverage, liquidity, and operating profitability.
            """)

            st.markdown("""
            | Credit Metric | Weight |
            |---|---:|
            | Interest Coverage | 30% |
            | Projected FCFF / Debt | 30% |
            | Net Debt / EBITDA | 20% |
            | Current Ratio | 10% |
            | EBITDA Margin | 10% |
            """)

            st.write("""
            Each metric receives a score between 1 and 7.
            The weighted composite score is mapped to a synthetic
            credit rating ranging from CCC to AAA.

            Rating caps are applied in cases of elevated leverage,
            insufficient interest coverage, or negative EBITDA
            in the presence of debt.

            The resulting credit rating determines an illustrative
            credit spread, which feeds directly into the company's
            estimated cost of debt and WACC.
            """)

            st.caption("""
            Credit scoring thresholds, weights, rating caps, and
            credit spreads are judgment-based modeling assumptions
            and are not calibrated to an external rating agency.
            """)

            st.divider()

            st.markdown("### Reverse DCF Analysis")

            st.markdown("""
            The reverse discounted cash flow (DCF) analysis evaluates
            the assumptions required to reconcile the model's intrinsic
            share value with the observed market price.

            The model independently solves for:

            - Market-implied weighted average cost of capital (WACC)
            - Starting revenue growth
            - Target revenue growth
            - Target EBIT margin

            The implied cost of equity, levered beta, and unlevered
            beta are subsequently derived from the implied WACC
            using the model's capital structure and CAPM framework.

            **Numerical Methodology**

            A reusable bisection algorithm iteratively evaluates
            valuation outcomes within predefined search boundaries
            until the calculated share value converges to the
            observed market price.

            **Interpretation and Limitations**

            - Each reverse DCF scenario varies one independent
            assumption while holding the remaining assumptions constant.
            - WACC and credit risk assumptions remain fixed when
            solving for operating assumptions.
            - Implied assumptions represent alternative scenarios
            and should not be applied simultaneously.
            - Results are conditional on the model's underlying
            assumptions and do not necessarily represent actual
            market expectations.
            - The reverse DCF assumes that changing an input moves
            intrinsic value consistently in one direction within
            the range being tested, without sudden jumps.
            - N/A indicates that a result could not be determined
            within the model's search parameters.
            """)

            st.divider()

            st.subheader("Data Sources")

            st.markdown("""
            **Industry and Valuation Data**

            - [Damodaran - Betas by Sector (US)](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/Betas.html)
            - [Damodaran - Return on Capital by Sector (US)](https://pages.stern.nyu.edu/adamodar/New_Home_Page/datafile/roc.html)

            Industry data as of January 2026 provides benchmarks
            for unlevered beta and sustainable returns on invested
            capital. Terminal ROIC assumptions reflect additional
            company-specific modeling judgment.
            """)

            st.markdown("""
            **Market-Wide Cost of Capital Assumptions**

            - Risk-free rate: 4.96%.
            - Implied equity risk premium: 4.62%.
            - Observation date: December 1, 2026.
            - Source: [Aswath Damodaran – NYU Stern](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/home.htm).

            The equity risk premium is derived from expected shareholder
            distributions and the prevailing market valuation of the
            S&P 500, accounting for the reinvestment required to sustain
            long-term earnings growth.
            """)

            st.markdown("""
            **Market Data**

            - [Yahoo Finance](https://finance.yahoo.com/)
            - [yfinance Documentation](https://ranaroussi.github.io/yfinance/)

            Market prices are used to calculate market capitalization,
            capital structure weights, relevered beta, and implied
            valuation upside or downside.
            """)

            st.markdown("**Company Financial Data**")

            st.caption("""
            Historical inputs are derived from annual and quarterly
            SEC filings. Forecast assumptions reflect independent
            analytical judgment and are not necessarily management guidance.
            """)

            with st.expander("Verizon (VZ)"):
                st.markdown("""
                **Financial Sources**

                - [FY2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/732712/000073271226000007/vz-20251231.htm)
                - [Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/732712/000073271226000052/vz-20260930.htm)

                **Methodology & Assumptions**

                - TTM financial results ended September 30, 2026.
                - Balance sheet dated September 30, 2026.
                - Financial data incorporates the Frontier acquisition.
                - Projected CAPEX includes normalized spectrum investment.
                - Forecasts reflect mature industry growth and
                  long-term capital investment requirements.""")

            with st.expander("Microsoft (MSFT)"):
                st.markdown("""
                **Financial Sources**

                - [FY2026 Form 10-K](https://www.sec.gov/Archives/edgar/data/789019/000119312526323660/msft-20260630.htm)
                - [Q1 FY2027 Form 10-Q](https://www.sec.gov/Archives/edgar/data/789019/000119312526436133/msft-20260930.htm)

                **Methodology & Assumptions**

                - TTM financial results ended September 30, 2026.
                - Balance sheet dated September 30, 2026.
                - Revenue growth gradually normalizes over the
                  forecast period.
                - CAPEX and depreciation assumptions reflect
                  elevated AI and data center investment.
                """)

            with st.expander("Walmart (WMT)"):
                st.markdown("""
                **Financial Sources**

                - [FY2026 Form 10-K](https://www.sec.gov/Archives/edgar/data/104169/000010416926000055/wmt-20260131.htm)
                - [Q3 FY2027 Form 10-Q](https://www.sec.gov/Archives/edgar/data/104169/000010416926000174/wmt-20261031.htm)

                **Methodology & Assumptions**

                - TTM financial results ended October 31, 2026.
                - Balance sheet dated October 31, 2026.
                - Operating margin expansion reflects potential
                  growth in higher-margin business activities.
                - Interest expense has been normalized for
                  a nonrecurring benefit.
                - Negative operating working capital reflects
                  the company's retail business model.
                """)

            with st.expander("ExxonMobil (XOM)"):
                st.markdown("""
                **Financial Sources**

                - [FY2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/34088/000003408826000045/xom-20251231.htm)
                - [Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/2115436/000211543626000020/xom-20260930.htm)

                **Methodology & Assumptions**

                - TTM financial results ended September 30, 2026.
                - Balance sheet dated September 30, 2026.
                - Equity affiliate investments are treated as
                  non-operating assets, with associated earnings
                  excluded from operating profit.
                - Forecast margins and capital expenditure
                  reflect normalized operating assumptions.
                  """)

            with st.expander("American Airlines (AAL)"):
                st.markdown("""
                **Financial Sources**

                - [FY2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/6201/000000620126000014/aal-20251231.htm)
                - [Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/6201/000000620126000065/aal-20260930.htm)

                **Methodology & Assumptions**

                - TTM financial results ended September 30, 2026.
                - Balance sheet dated September 30, 2026.
                - Forecast margins assume a gradual recovery
                  in operating profitability.
                - Capital expenditure reflects ongoing fleet
                  investment requirements.
                - The tax rate reflects normalized long-term
                  profitability.
                  """)

            st.divider()

            st.subheader("Company Specific Limitations Discussion")

            st.markdown("""
            - **Verizon:** TTM financial results capture only a
                partial period of Frontier's operations and may not fully
                reflect acquisition-related synergies or integration costs.
                Future cash flows remain sensitive to competitive pricing,
                wireless spectrum investment, infrastructure requirements,
                and the refinancing of existing debt obligations.

            - **Microsoft:** Future returns on AI and data center
                infrastructure investment remain highly uncertain.
                The model assumes gradual normalization of revenue growth,
                capital expenditure, and depreciation rates, which may
                not fully capture the long-term monetization potential
                of AI products and services or the timing of returns
                on current capital investments.

            - **Walmart:** Walmart's unlevered beta reflects a
                company-specific adjustment to industry benchmarks.
                The model does not separately forecast higher-margin
                advertising, membership, and marketplace activities,
                while generalized credit thresholds may understate
                the company's creditworthiness.

            - **ExxonMobil:** Earnings and cash flows are highly
                sensitive to commodity prices, geopolitical developments,
                and industry cycles. Normalized operating margin and
                capital expenditure assumptions may not fully capture
                commodity price volatility, changes in production costs,
                or the long-term impact of the global energy transition.

            - **American Airlines:** American Airlines' elevated leverage,
                weak interest coverage, and cyclical operating performance
                create substantial valuation uncertainty. Traditional DCF
                valuation does not explicitly capture the option-like
                characteristics of distressed equity, potential debt
                restructuring, or refinancing risk. Future profitability
                also remains highly sensitive to fuel prices, labor costs,
                and economic conditions.
                """)



            st.subheader("Assumptions & General Limitations")

            st.markdown("""
            - **Financial Data:** Company presets incorporate trailing
            twelve-month financial results and quarterly balance sheet
            data. Historical inputs are manually reconciled and are
            not automatically updated.

            - **Market Data:** Share prices are retrieved from Yahoo
            Finance using the yfinance Python library and cached
            for 24 hours. Historical preset prices are used when
            data retrieval is unavailable. Users may manually
            override market prices for scenario analysis.
            Price sources and observation dates are displayed
            when available. Market data may be delayed.

            - **Forecast Assumptions:** Revenue growth, target
            operating margins, terminal growth, and terminal
            ROIC reflect analytical judgment and are subject
            to uncertainty.

            - **Operating Working Capital:** Simplified estimates
            are derived from reported balance sheet accounts.

            - **Capital Structure:** Book values of debt and
            non-controlling interests are used as proxies
            for market values.

            - **Cost of Capital:** The model assumes a constant
            WACC throughout the forecast and terminal periods.

            - **Credit Ratings:** Synthetic ratings and credit
            spreads are illustrative and do not represent
            official credit ratings or observed market spreads.

            - **Terminal Value:** Valuations may be highly
            sensitive to long-term growth, profitability,
            reinvestment, and discount rate assumptions.

            - **Sector Comparability:** Credit scoring thresholds are
            applied consistently across industries but do not explicitly
            account for sector-specific financial characteristics.

            - **Financial Distress:** Equity valuations are floored at
            zero. The model does not explicitly incorporate restructuring
            scenarios, default probabilities, or equity option value.
            """)

            st.divider()

            st.subheader("Project Background")

            st.write("""
            Developed by Max McCullough, this project combines financial
            analysis and valuation concepts studied through the CFA Program
            with programming skills developed through Harvard University's
            CS50 Introduction to Programming with Python.

            ChatGPT was utilized as a collaborative tool for programming,
            debugging, financial research, and model development. The project
            demonstrates the practical integration of financial theory,
            programming, and artificial intelligence in investment analysis.
            """)

            st.markdown("""
            **Feedback & Contact**

            I welcome any feedback, questions, or suggestions regarding
            the model, its methodology, or opportunities for further
            development. Feel free to reach out at
            [max@stefan.com](mailto:max@stefan.com).
            """)

            st.markdown("""
            Built using Python, Streamlit, Pandas, and Altair.""")

            st.markdown(st.link_button("""
            "View Source Code on GitHub",
            "https://github.com/max45mccull/equity-valuation""")

            st.caption("""© December 28, 2026 | Max McCullough. All rights reserved.
            This application was developed for educational and analytical
            purposes and does not constitute investment advice.
            """)
