import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import re

st.set_page_config(page_title="Sold Stocks Tracker", layout="wide")
st.title("📊 Sold Stocks Tracker & Notional P&L (INR)")

# Pre-mapped overrides for Indian stocks/ETFs whose Groww names or ISINs
# may not match cleanly via Yahoo Finance's search endpoint
ISIN_TO_YAHOO = {
    "INE931S01010": "ADANIENSOL.NS",
    "INE423A01024": "ADANIENT.NS",
    "INE364U01010": "ADANIGREEN.NS",
    "INE742F01042": "ADANIPORTS.NS",
    "INE399L01023": "ATGL.NS",
    "INE00WC01027": "AFFLE.NS",
    "INE885A01032": "ARE&M.NS",
    "INE0Y8W01025": "ANLON.NS",
    "INE914M01019": "ASTERDM.NS",
    "INE192R01011": "DMART.NS",
    "INE917I01010": "BAJAJ-AUTO.NS",
    "INE296A01024": "BAJFINANCE.NS",
    "INE296A01032": "BAJFINANCE.NS",
    "INE118A01012": "BAJAJHLDNG.NS",
    "INE377Y01014": "BAJAJHFL.NS",
    "INE011E01029": "BALUFORGE.NS",
    "INE084A01016": "BANKINDIA.NS",
    "INE171Z01026": "BDL.NS",
    "INE263A01024": "BEL.NS",
    "INE323A01026": "BOSCHLTD.NS",
    "INE118H01025": "BSE.NS",
    "INE0BV301023": "MAPMYINDIA.NS",
    "INE476A01022": "CANBK.NS",
    "INE736A01011": "CDSL.NS",
    "INE121A01024": "CHOLAFIN.NS",
    "INE522F01014": "COALINDIA.NS",
    "INE338H01029": "CONCORDBIO.NS",
    "INE741K01010": "CREDITACC.NS",
    "INE055S01018": "CYIENTDLM.NS",
    "INE124G01033": "DELTACORP.NS",
    "INE935N01020": "DIXON.NS",
    "INE532F01054": "EDELWEISS.NS",
    "INE066A01021": "EICHERMOT.NS",
    "INE205B01023": "ELECON.NS",
    "INE0LLY01014": "EIEL.NS",
    "INE758T01015": "ETERNAL.NS",
    "INE529A01010": "FMGOETZE.NS",
    "INE382Z01011": "GRSE.NS",
    "INE486R01017": "GPTHEALTH.NS",
    "INE266D01021": "GRAUWEIL.BO",
    "INE040A01034": "HDFCBANK.NS",
    "INE038A01020": "HINDALCO.NS",
    "INE066F01020": "HAL.NS",
    "INE531E01026": "HINDCOPPER.NS",
    "INE030A01027": "HINDUNILVR.NS",
    "INE671A01010": "HONAUT.NS",
    "INE335Y01020": "IRCTC.NS",
    "INE053F01010": "IRFC.NS",
    "INE009A01021": "INFY.NS",
    "INE646L01027": "INDIGO.NS",
    "INE115Q01022": "IKS.NS",
    "INE324A01032": "JINDALSAW.NS",
    "INE758E01017": "JIOFIN.NS",
    "INE121E01018": "JSWENERGY.NS",
    "INE980O01024": "JYOTICNC.NS",
    "INE303R01014": "KALYANKJIL.NS",
    "INF174KA1IA5": "KOTAKALPHA.NS",
    "INE04I401011": "KPITTECH.NS",
    "INE018A01030": "LT.NS",
    "INE0J1Y01017": "LICI.NS",
    "INE101A01026": "M&M.NS",
    "INE201A01024": "MANALIPETC.NS",
    "INF247L01DJ0": "MODEFENCE.NS",
    "INE454M01024": "NAGAFERT.NS",
    "INE410P01011": "NH.NS",
    "INE095N01031": "NBCC.NS",
    "INE848E01016": "NHPC.NS",
    "INF732E01045": "JUNIORBEES.NS",
    "INE584A01023": "NMDC.NS",
    "INE093I01010": "OBEROIRLTY.NS",
    "INE881D01027": "OFSS.NS",
    "INE750A01020": "ORIENTHOT.NS",
    "INE603J01030": "PIIND.NS",
    "INE455K01017": "POLYCAB.NS",
    "INE074A01025": "PRAJIND.NS",
    "INE811K01011": "PRESTIGE.NS",
    "INE160A01022": "PNB.NS",
    "INE777K01022": "RRKABEL.NS",
    "INE415G01027": "RVNL.NS",
    "INE399K01017": "RTNPOWER.NS",
    "INE002A01018": "RELIANCE.NS",
    "INE775A01035": "MOTHERSON.NS",
    "INE170E01023": "SATIA.NS",
    "INE274V01019": "SHANKARA.NS",
    "INE24OJ01029": "SHANKARA.NS",
    "INE721A01013": "SHRIRAMFIN.NS",
    "INE1NPP01017": "ENRIN.NS",
    "INE480C01038": "SDBL.NS",
    "INE179O01031": "SPRIGHT.BO",
    "INE062A01020": "SBIN.NS",
    "INE114A01011": "SAIL.NS",
    "INE00M201021": "SWSOLAR.NS",
    "INE00H001014": "SWIGGY.NS",
    "INE483C01032": "TANLA.NS",
    "INE467B01029": "TCS.NS",
    "INE670A01012": "TATAELXSI.NS",
    "IN9155A01020": "TATAMTRDVR.NS",
    "INE155A01022": "TMPV.NS",
    "INE245A01021": "TATAPOWER.NS",
    "INE683A01023": "SOUTHBANK.NS",
    "INE683A20015": "SOUTHBANK.NS",
    "INE615H01020": "TITAGARH.NS",
    "INE454P01035": "TRANSRAILL.NS",
    "INE849A01020": "TRENT.NS",
    "INE00U401027": "UNIECOM.NS",
    "INE879I01012": "DBREALTY.NS",
    "INE200M01039": "VBL.NS",
    "INE078V01014": "VIKRAMSOLR.NS",
    "INE01EA01019": "VMM.NS",
    "INE669E01016": "IDEA.NS",
    "INE377N01017": "WAAREEENER.NS",
    "INE299N01021": "WAAREERTL.NS",
    "INE075A01022": "WIPRO.NS",
    "INE528G01035": "YESBANK.NS",
    "INE256A01028": "ZEEL.NS",
}


@st.cache_data(ttl=86400)
def resolve_indian_ticker(stock_name: str, isin: str) -> str | None:
    """Resolve ISIN or Indian stock name to a Yahoo Finance .NS or .BO ticker."""
    isin = str(isin).strip() if pd.notna(isin) else ""
    if isin in ISIN_TO_YAHOO:
        return ISIN_TO_YAHOO[isin]

    # Fallback: query Yahoo Finance search API using ISIN first, then cleaned name
    headers = {"User-Agent": "Mozilla/5.0"}
    queries = [q for q in [isin, re.sub(r"\b(LIMITED|LTD\.?|INDIA|IND)\b", "", str(stock_name), flags=re.I).strip()] if q]
    for query in queries:
        try:
            url = f"https://query2.finance.yahoo.com/v1/finance/search?q={requests.utils.quote(query)}&quotesCount=5"
            resp = requests.get(url, headers=headers, timeout=5).json()
            quotes = resp.get("quotes", [])
            for q in quotes:
                sym = q.get("symbol", "")
                if sym.endswith(".NS") or sym.endswith(".BO"):
                    return sym
        except Exception:
            continue
    return None


@st.cache_data(ttl=300)
def get_live_price(ticker: str) -> float | None:
    """Fetch the latest closing/market price for a single Yahoo Finance ticker."""
    try:
        hist = yf.Ticker(ticker).history(period="5d")
        if not hist.empty:
            return float(hist["Close"].dropna().iloc[-1])
    except Exception:
        pass
    return None


@st.cache_data(ttl=300)
def get_usd_inr() -> tuple[float, bool]:
    """Fetch live USD to INR rate."""
    rate = get_live_price("INR=X")
    if rate is not None:
        return rate, True
    return 92.50, False


def parse_uploaded_file(uploaded_file, threshold_pct: float) -> pd.DataFrame:
    """Normalize either the US lot Excel or the Groww Indian P&L report into a common schema."""
    xls = pd.ExcelFile(uploaded_file)

    # Case 1: Standard US/Custom format (e.g., sold_stocks_lots_final.xlsx)
    if "Sheet1" in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name="Sheet1")
        if {"Ticker", "Sell_Price", "Quantity"}.issubset(df.columns):
            df = df.dropna(subset=["Ticker", "Sell_Price", "Quantity"]).copy()
            df["Stock_Name"] = df["Ticker"]
            df["Market"] = df["Ticker"].apply(
                lambda t: "India" if str(t).endswith((".NS", ".BO")) else "US"
            )
            if "Threshold_Price" not in df.columns:
                df["Threshold_Price"] = df["Sell_Price"] * (1 - threshold_pct / 100.0)
            if "Trade_Date" not in df.columns:
                df["Trade_Date"] = ""
            return df[["Market", "Stock_Name", "Ticker", "Trade_Date", "Quantity", "Sell_Price", "Threshold_Price"]]

    # Case 2: Indian Broker P&L Report (e.g., Groww Trade Level report)
    if "Trade Level" in xls.sheet_names:
        raw = pd.read_excel(xls, sheet_name="Trade Level", header=None)
        header_idx = raw[raw[0] == "Stock name"].index
        if len(header_idx) > 0:
            start_row = header_idx[0]
            headers = raw.iloc[start_row].tolist()
            trades = raw.iloc[start_row + 1 :].copy()
            trades.columns = headers

            # Stop before the 'Unrealised trades' section
            stop_idx = trades[trades["Stock name"] == "Unrealised trades"].index
            if len(stop_idx) > 0:
                trades = trades.loc[: stop_idx[0] - 1]

            trades = trades.dropna(subset=["Stock name", "Quantity", "Sell price"]).copy()
            trades["Quantity"] = pd.to_numeric(trades["Quantity"], errors="coerce")
            trades["Sell_Price"] = pd.to_numeric(trades["Sell price"], errors="coerce")
            trades = trades[trades["Quantity"] > 0]

            # Exclude intraday trades (same buy & sell date) and 0-price corporate actions if desired
            if "Buy date" in trades.columns and "Sell date" in trades.columns:
                trades = trades[trades["Buy date"] != trades["Sell date"]]

            # Resolve tickers once per unique (Stock name, ISIN)
            unique_pairs = trades[["Stock name", "ISIN"]].drop_duplicates()
            ticker_map = {
                (row["Stock name"], row["ISIN"]): resolve_indian_ticker(row["Stock name"], row["ISIN"])
                for _, row in unique_pairs.iterrows()
            }

            trades["Ticker"] = trades.apply(lambda r: ticker_map.get((r["Stock name"], r["ISIN"])), axis=1)
            trades["Market"] = "India"
            trades["Stock_Name"] = trades["Stock name"]
            trades["Trade_Date"] = trades["Sell date"].astype(str)
            trades["Threshold_Price"] = trades["Sell_Price"] * (1 - threshold_pct / 100.0)
            return trades[["Market", "Stock_Name", "Ticker", "Trade_Date", "Quantity", "Sell_Price", "Threshold_Price"]]

    st.warning(f"Unrecognized file structure in `{uploaded_file.name}`.")
    return pd.DataFrame()


# --- Sidebar Controls ---
with st.sidebar:
    st.header("⚙️ Settings")
    default_threshold_pct = st.slider(
        "Default Dip Alert Threshold (% below Sell Price)",
        min_value=1.0,
        max_value=25.0,
        value=5.0,
        step=0.5,
        help="Used for files without a Threshold_Price column (like Indian broker reports).",
    )
    market_filter = st.multiselect("Filter by Market", options=["US", "India"], default=["US", "India"])

uploaded_files = st.file_uploader(
    "Upload your US and/or Indian sold stocks Excel files",
    type=["xlsx"],
    accept_multiple_files=True,
)

if uploaded_files:
    all_lots = []
    for f in uploaded_files:
        parsed = parse_uploaded_file(f, default_threshold_pct)
        if not parsed.empty:
            all_lots.append(parsed)

    if not all_lots:
        st.error("No valid sold stock rows could be parsed from the uploaded file(s).")
        st.stop()

    combined_df = pd.concat(all_lots, ignore_index=True)
    combined_df = combined_df[combined_df["Market"].isin(market_filter)]

    # Fetch live USD/INR rate
    usd_inr, is_live_fx = get_usd_inr()
    if is_live_fx:
        st.caption(f"Live FX Rate: **1 USD = ₹{usd_inr:,.2f}**")
    else:
        st.warning(f"Could not fetch live USD/INR. Using fallback rate: ₹{usd_inr:,.2f}")

    # Fetch unique ticker prices once (avoids 271 duplicate API calls for Indian lots)
    valid_tickers = sorted(combined_df["Ticker"].dropna().unique().tolist())
    unresolved = combined_df[combined_df["Ticker"].isna()]["Stock_Name"].unique().tolist()

    progress_text = f"Fetching live prices for {len(valid_tickers)} unique tickers..."
    my_bar = st.progress(0, text=progress_text)
    price_cache = {}

    for i, t in enumerate(valid_tickers):
        price_cache[t] = get_live_price(t)
        my_bar.progress((i + 1) / max(len(valid_tickers), 1), text=progress_text)
    my_bar.empty()

    results = []
    failed_tickers = set(unresolved)

    for _, row in combined_df.iterrows():
        ticker = row["Ticker"]
        live_price = price_cache.get(ticker) if pd.notna(ticker) else None

        if live_price is None:
            failed_tickers.add(f"{row['Stock_Name']} ({ticker})")
            continue

        sell_price = float(row["Sell_Price"])
        threshold = float(row["Threshold_Price"])
        qty = float(row["Quantity"])

        if row["Market"] == "US":
            live_price_inr = live_price * usd_inr
            sell_price_inr = sell_price * usd_inr
            threshold_inr = threshold * usd_inr
        else:
            live_price_inr = live_price
            sell_price_inr = sell_price
            threshold_inr = threshold

        pnl_inr = (live_price_inr - sell_price_inr) * qty
        status = "🚨 TRIGGERED" if live_price_inr <= threshold_inr else "Watching"

        results.append({
            "Market": row["Market"],
            "Stock": row["Stock_Name"],
            "Ticker": ticker,
            "Sell Date": row["Trade_Date"],
            "Qty": round(qty, 4),
            "Current Price (INR)": round(live_price_inr, 2),
            "Sell Price (INR)": round(sell_price_inr, 2),
            "Threshold (INR)": round(threshold_inr, 2),
            "Notional P&L (INR)": round(pnl_inr, 2),
            "Status": status,
        })

    if failed_tickers:
        with st.expander(f"⚠️ Could not fetch live prices for {len(failed_tickers)} symbol(s)"):
            st.write(", ".join(sorted(failed_tickers)))

    results_df = pd.DataFrame(results)

    if not results_df.empty:
        # Summary KPI Metrics
        total_pnl = results_df["Notional P&L (INR)"].sum()
        us_pnl = results_df[results_df["Market"] == "US"]["Notional P&L (INR)"].sum()
        in_pnl = results_df[results_df["Market"] == "India"]["Notional P&L (INR)"].sum()

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Notional P&L (INR)", f"₹{total_pnl:,.2f}")
        col2.metric("US Stocks Notional P&L (INR)", f"₹{us_pnl:,.2f}")
        col3.metric("Indian Stocks Notional P&L (INR)", f"₹{in_pnl:,.2f}")

        def highlight_alerts(val):
            return "background-color: #ff4b4b; color: white" if val == "🚨 TRIGGERED" else ""

        st.dataframe(
            results_df.style.map(highlight_alerts, subset=["Status"]),
            use_container_width=True,
        )
    else:
        st.warning("No valid data could be fetched. Check your tickers or internet connection.")
