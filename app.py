import streamlit as st
import pandas as pd
import plotly.express as px

# ------------------------
# Page Config
# ------------------------
st.set_page_config(page_title="Dual Listing Simulator", layout="wide")
st.title("Dual Listing Risk/Reward Simulator")

# ------------------------
# Session State Initialization
# ------------------------
if 'companies' not in st.session_state:
    st.session_state.companies = []

# Input defaults
defaults = {
    "company_name": "",
    "primary_exchange": "",
    "secondary_exchange": "",
    "ipo_price_primary": 1.0,
    "ipo_price_secondary": 1.0,
    "shares_outstanding": 1000,
    "fx_rate": 1.0
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ------------------------
# Sidebar Inputs
# ------------------------
st.sidebar.header("Add a New Company")
company_name = st.sidebar.text_input("Company Name", st.session_state.company_name)
primary_exchange = st.sidebar.text_input("Primary Exchange", st.session_state.primary_exchange)
secondary_exchange = st.sidebar.text_input("Secondary Exchange", st.session_state.secondary_exchange)
ipo_price_primary = st.sidebar.number_input("IPO Price Primary", min_value=0.01, value=st.session_state.ipo_price_primary)
ipo_price_secondary = st.sidebar.number_input("IPO Price Secondary", min_value=0.0, value=st.session_state.ipo_price_secondary)
shares_outstanding = st.sidebar.number_input("Shares Outstanding", min_value=0, value=st.session_state.shares_outstanding)
fx_rate = st.sidebar.number_input("FX Rate (Secondary → Primary)", min_value=0.01, value=st.session_state.fx_rate)

# ------------------------
# Add Company Button
# ------------------------
if st.sidebar.button("Add Company"):
    if ipo_price_primary <= 0 or fx_rate <= 0:
        st.sidebar.error("IPO Price Primary and FX Rate must be greater than 0.")
    else:
        price_diff_pct = ((ipo_price_secondary - ipo_price_primary)/ipo_price_primary)*100
        currency_adjusted_gain = (ipo_price_secondary / fx_rate) - ipo_price_primary
        rri = abs(price_diff_pct)*0.1
        if abs(price_diff_pct) > 5:
            arbitrage_signal = "High"
        elif abs(price_diff_pct) > 2:
            arbitrage_signal = "Medium"
        else:
            arbitrage_signal = "Low"

        st.session_state.companies.append({
            "Company": company_name,
            "Primary Exchange": primary_exchange,
            "Secondary Exchange": secondary_exchange,
            "Price Diff %": round(price_diff_pct,2),
            "Currency-adjusted Gain": round(currency_adjusted_gain,2),
            "RRI": round(rri,2),
            "Arbitrage Signal": arbitrage_signal
        })

        # Reset inputs
        for key in defaults:
            st.session_state[key] = defaults[key]

# ------------------------
# Display Companies
# ------------------------
if st.session_state.companies:
    df = pd.DataFrame(st.session_state.companies)

    # ----- FILTER & SORT -----
    st.subheader("🔍 Filter & Sort Companies")
    filter_signal = st.selectbox("Filter by Arbitrage Signal", ["All","High","Medium","Low"])
    sort_column = st.selectbox("Sort by", ["Company", "Price Diff %", "Currency-adjusted Gain", "RRI"])
    ascending = st.checkbox("Ascending", value=True)

    filtered_df = df if filter_signal=="All" else df[df["Arbitrage Signal"]==filter_signal]
    filtered_df = filtered_df.sort_values(by=sort_column, ascending=ascending)

    # Optional: search by company name
    search_text = st.text_input("Search Company Name")
    if search_text:
        filtered_df = filtered_df[filtered_df["Company"].str.contains(search_text, case=False)]

    # Summary Metrics
    st.subheader("📊 Summary Metrics")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Companies", len(filtered_df))
    col2.metric("High Arbitrage Opportunities", sum(filtered_df["Arbitrage Signal"]=="High"))
    col3.metric("Average RRI", round(filtered_df["RRI"].mean(),2))

    # Color-coded table
    def color_signal(val):
        color = 'red' if val=='High' else 'orange' if val=='Medium' else 'green'
        return f'background-color: {color}'

    st.subheader("🏢 Companies Added")
    st.dataframe(filtered_df.style.applymap(color_signal, subset=['Arbitrage Signal']), height=300)

    # ------------------------
    # Plotly Charts
    # ------------------------
    st.subheader("📈 Visualizations")
    chart_col1, chart_col2 = st.columns(2)

    fig_price = px.bar(filtered_df,
                       x="Company",
                       y="Price Diff %",
                       color="Arbitrage Signal",
                       color_discrete_map={"High":"red","Medium":"orange","Low":"green"},
                       text="Price Diff %",
                       title="Price Differential % by Company")
    fig_price.update_layout(yaxis_title="% Difference", xaxis_title="Company")
    fig_price.update_traces(textposition='outside')

    fig_rri = px.bar(filtered_df,
                     x="Company",
                     y="RRI",
                     color="Arbitrage Signal",
                     color_discrete_map={"High":"red","Medium":"orange","Low":"green"},
                     text="RRI",
                     title="Risk/Reward Index by Company")
    fig_rri.update_layout(yaxis_title="RRI", xaxis_title="Company")
    fig_rri.update_traces(textposition='outside')

    with chart_col1:
        st.plotly_chart(fig_price, use_container_width=True)
    with chart_col2:
        st.plotly_chart(fig_rri, use_container_width=True)

    # ------------------------
    # CSV Download
    # ------------------------
    csv = filtered_df.to_csv(index=False)
    st.download_button("💾 Download CSV", data=csv, file_name="dual_listing_results.csv")