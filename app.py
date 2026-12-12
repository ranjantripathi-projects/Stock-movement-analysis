import csv
import io
import logging
import re

import pandas as pd
import streamlit as st
import yfinance as yf

# yfinance logs a noisy "possibly delisted" error for every symbol it cannot find;
# the app already reports those to the user, so keep the console quiet.
logging.getLogger("yfinance").setLevel(logging.CRITICAL)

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
    "INE0Y8W01025": "AHCL.NS",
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
    "INF174KA1IA5": "ALPHA.NS",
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
    "INE24OJ01029": "BUILDPRO.NS",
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
    "IN9155A01020": "TMPV.NS",  # DVR shares were converted to ordinary Tata Motors shares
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


# ---------------------------------------------------------------------------
# Column detection
# ---------------------------------------------------------------------------
# Every broker names its columns differently (Groww: "Stock name" / "Sell price",
# Zerodha: "Symbol" / "Trade Type" / "Price", the custom sheet: "Ticker" /
# "Sell_Price"). Headers are normalised (lower case, "_" -> " ", currency tags
# like "($)" or "(₹)" removed) and matched against these aliases.
NAME_ALIASES = ["stock name", "scrip name", "company name", "security name", "stock", "scrip", "name", "instrument"]
SYMBOL_ALIASES = ["ticker", "symbol", "trading symbol", "tradingsymbol", "nse symbol", "scrip code"]
ISIN_ALIASES = ["isin", "isin code"]
QTY_ALIASES = ["quantity", "qty", "qty.", "sell quantity", "sell qty", "sold quantity", "shares"]
SELL_PRICE_ALIASES = [
    "sell price", "sell avg price", "avg sell price", "avg. sell price", "sell average",
    "sell avg", "sell rate", "sale price", "sell price per unit", "exit price",
]
SELL_VALUE_ALIASES = ["sell value", "sale value", "sell amount", "sell turnover"]
PRICE_ALIASES = ["price", "trade price", "rate", "avg price", "average price"]  # only with a side column
SIDE_ALIASES = ["side", "trade type", "buy/sell", "transaction type", "type", "action"]
SELL_DATE_ALIASES = ["sell date", "sale date", "exit date", "trade date", "date", "order execution time"]
BUY_DATE_ALIASES = ["buy date", "purchase date", "entry date"]
THRESHOLD_ALIASES = ["threshold price"]
MARKET_ALIASES = ["market", "exchange", "country"]

INDIAN_SECTION_SHEETS = {"trade level"}  # Groww P&L report
INDIAN_EXCHANGE_SUFFIX = (".NS", ".BO")
STOP_SECTION_PREFIXES = ("unrealised", "unrealized", "open positions", "holdings")


def norm(value) -> str:
    text = re.sub(r"\((\$|₹|rs\.?|inr|usd)\)", " ", str(value), flags=re.I)
    text = text.replace("_", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", text).strip().lower()


def pick(columns: list[str], aliases: list[str]) -> str | None:
    """Return the first column (by alias priority) whose normalised name is an alias."""
    lookup = {}
    for c in columns:
        lookup.setdefault(norm(c), c)
    for alias in aliases:
        if alias in lookup:
            return lookup[alias]
    return None


def to_number(series: pd.Series) -> pd.Series:
    """Parse numbers that Indian reports often store as text: '₹1,23,456.50', '1,000', ' 12 '."""
    if pd.api.types.is_numeric_dtype(series):
        return series.astype(float)
    cleaned = (
        series.astype(str)
        .str.replace(r"[₹$,\s]|Rs\.?|INR", "", regex=True)
        .str.replace(r"^\((.*)\)$", r"-\1", regex=True)  # (123) -> -123
    )
    return pd.to_numeric(cleaned, errors="coerce")


def to_date(series: pd.Series) -> pd.Series:
    """Indian reports use DD-MM-YYYY; parse day-first so 05-04-2025 is 5 April, not 4 May."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series.dt.normalize()

    def parse_one(v):
        if isinstance(v, pd.Timestamp):
            return v
        text = str(v).strip() if pd.notna(v) else ""
        if not text:
            return pd.NaT
        iso = bool(re.match(r"^\d{4}-\d{1,2}-\d{1,2}", text))  # 2025-05-02 is always year-month-day
        return pd.to_datetime(text, dayfirst=not iso, errors="coerce")

    return pd.to_datetime(series.apply(parse_one), errors="coerce").dt.normalize()


def find_header_rows(raw: pd.DataFrame) -> list[int]:
    """Rows that look like a trade table header (a name/ticker column + a quantity column + a sell price)."""
    hits = []
    for idx in range(len(raw)):
        cells = [norm(v) for v in raw.iloc[idx].tolist() if pd.notna(v) and str(v).strip()]
        if len(cells) < 3:
            continue
        has_name = any(c in NAME_ALIASES or c in SYMBOL_ALIASES for c in cells)
        has_qty = any(c in QTY_ALIASES for c in cells)
        has_sell = any(c in SELL_PRICE_ALIASES or c in SELL_VALUE_ALIASES for c in cells) or (
            any(c in SIDE_ALIASES for c in cells) and any(c in PRICE_ALIASES for c in cells)
        )
        if has_name and has_qty and has_sell:
            hits.append(idx)
    return hits


def guess_currency(raw: pd.DataFrame, header_row: int) -> str | None:
    """Look for '$' / '₹' / 'INR' / 'USD' in the header and in the summary rows above it."""
    text = " ".join(str(v) for v in raw.iloc[: header_row + 1].values.ravel() if pd.notna(v))
    if re.search(r"₹|\bINR\b|\bRs\.?(?=[\s\d(]|$)", text):
        return "INR"
    if re.search(r"\$|\bUSD\b", text):
        return "USD"
    return None


def is_symbol_like(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Z0-9&\-]+(\.(NS|BO))?", value))


def classify_market(row, sheet_is_indian: bool, currency: str | None) -> str:
    market = norm(row.get("Market_Hint", ""))
    if market in {"nse", "bse", "india", "in", "inr", "nse/bse"}:
        return "India"
    if market in {"us", "usa", "nyse", "nasdaq", "amex", "arca", "usd"}:
        return "US"
    symbol = str(row.get("Symbol_Hint", "") or "").upper()
    if symbol.endswith(INDIAN_EXCHANGE_SUFFIX):
        return "India"
    isin = str(row.get("ISIN", "") or "").upper()
    if re.fullmatch(r"IN[A-Z0-9]{10}", isin):
        return "India"
    if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{10}", isin):
        return "US"
    if sheet_is_indian or currency == "INR":
        return "India"
    return "US"


def parse_table(raw: pd.DataFrame, header_row: int, sheet_name: str, threshold_pct: float) -> pd.DataFrame:
    headers = []
    for i, h in enumerate(raw.iloc[header_row].tolist()):
        h = str(h).strip() if pd.notna(h) and str(h).strip() else f"col_{i}"
        headers.append(h if h not in headers else f"{h}_{i}")
    df = raw.iloc[header_row + 1 :].copy()
    df.columns = headers
    cols = list(df.columns)

    name_col = pick(cols, NAME_ALIASES)
    symbol_col = pick(cols, SYMBOL_ALIASES)
    isin_col = pick(cols, ISIN_ALIASES)
    qty_col = pick(cols, QTY_ALIASES)
    side_col = pick(cols, SIDE_ALIASES)
    if side_col:  # only treat it as a buy/sell column if it really holds BUY/SELL values
        sides = set(df[side_col].dropna().astype(str).str.strip().str.upper())
        if not sides & {"BUY", "SELL", "B", "S", "SOLD", "SALE"}:
            side_col = None
    sell_col = pick(cols, SELL_PRICE_ALIASES) or (pick(cols, PRICE_ALIASES) if side_col else None)
    sell_value_col = pick(cols, SELL_VALUE_ALIASES)
    sell_date_col = pick(cols, SELL_DATE_ALIASES)
    buy_date_col = pick(cols, BUY_DATE_ALIASES)
    threshold_col = pick(cols, THRESHOLD_ALIASES)
    market_col = pick(cols, MARKET_ALIASES)
    label_col = name_col or symbol_col

    # Cut the table at the next section (e.g. Groww's "Unrealised trades") or at the next header row.
    first_cells = df[label_col].astype(str).map(norm)
    stop = first_cells.str.startswith(STOP_SECTION_PREFIXES) | first_cells.isin(
        [norm(label_col), "stock name", "symbol"]
    )
    if stop.any():
        df = df.loc[: stop[stop].index[0] - 1]

    if side_col:
        df = df[df[side_col].astype(str).str.strip().str.upper().isin(["SELL", "S", "SOLD", "SALE"])]

    out = pd.DataFrame(index=df.index)
    out["Stock_Name"] = df[name_col].astype(str).str.strip() if name_col else df[symbol_col].astype(str).str.strip()
    out["Symbol_Hint"] = df[symbol_col].astype(str).str.strip() if symbol_col else ""
    out["ISIN"] = df[isin_col].fillna("").astype(str).str.strip().str.upper() if isin_col else ""
    out["Quantity"] = to_number(df[qty_col]).abs()
    if sell_col:
        out["Sell_Price"] = to_number(df[sell_col])
    else:  # e.g. Zerodha P&L only has total "Sell Value"
        out["Sell_Price"] = to_number(df[sell_value_col]) / out["Quantity"]
    out["Market_Hint"] = df[market_col].fillna("").astype(str) if market_col else ""
    out["Threshold_Price"] = to_number(df[threshold_col]) if threshold_col else float("nan")
    sell_dates = to_date(df[sell_date_col]) if sell_date_col else pd.Series(pd.NaT, index=df.index)
    out["Trade_Date"] = sell_dates.dt.strftime("%Y-%m-%d").fillna("")

    # Drop totals, section labels and blank rows: a real trade has a name, a quantity and a sell price.
    out = out[
        out["Stock_Name"].ne("")
        & ~out["Stock_Name"].str.lower().isin(["nan", "none", "total", "grand total"])
        & (out["Quantity"] > 0)
        & (out["Sell_Price"] > 0)
    ]

    # Exclude intraday trades (bought and sold the same day). Compare parsed dates, not raw cells,
    # because one column can be a datetime and the other a 'DD-MM-YYYY' string.
    if buy_date_col and sell_date_col:
        buy_dates = to_date(df.loc[out.index, buy_date_col])
        same_day = buy_dates.notna() & sell_dates.loc[out.index].notna() & (buy_dates == sell_dates.loc[out.index])
        out = out[~same_day]

    currency = guess_currency(raw, header_row)
    sheet_is_indian = norm(sheet_name) in INDIAN_SECTION_SHEETS
    out["Market"] = out.apply(lambda r: classify_market(r, sheet_is_indian, currency), axis=1)
    out["Threshold_Price"] = out["Threshold_Price"].where(
        out["Threshold_Price"] > 0, out["Sell_Price"] * (1 - threshold_pct / 100.0)
    )
    return out.reset_index(drop=True)


def read_raw_sheets(uploaded_file) -> dict[str, pd.DataFrame]:
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        text = uploaded_file.getvalue().decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        width = max((len(r) for r in rows), default=0)
        rows = [r + [None] * (width - len(r)) for r in rows]
        raw = pd.DataFrame(rows).replace("", None)
        return {"csv": raw}
    xls = pd.ExcelFile(uploaded_file)
    return {s: pd.read_excel(xls, sheet_name=s, header=None) for s in xls.sheet_names}


def parse_uploaded_file(uploaded_file, threshold_pct: float) -> pd.DataFrame:
    """Normalise a US lot sheet, a Groww P&L report, a Zerodha/other tradebook, etc. into one schema."""
    try:
        sheets = read_raw_sheets(uploaded_file)
    except Exception as exc:
        st.warning(f"Could not read `{uploaded_file.name}`: {exc}")
        return pd.DataFrame()

    frames = []
    for sheet_name, raw in sheets.items():
        if raw.empty:
            continue
        for header_row in find_header_rows(raw):
            try:
                parsed = parse_table(raw, header_row, sheet_name, threshold_pct)
            except Exception as exc:
                st.warning(f"Skipped a table in `{uploaded_file.name}` / {sheet_name}: {exc}")
                continue
            # Only the first table with sold trades on a sheet is used (Groww lists
            # unrealised holdings in a second table below the realised trades).
            if not parsed.empty:
                frames.append(parsed)
                break

    if not frames:
        st.warning(
            f"Unrecognized file structure in `{uploaded_file.name}`: no table with a stock name/ticker, "
            "quantity and sell price column was found."
        )
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------------------
# Ticker resolution and prices
# ---------------------------------------------------------------------------
def clean_company_name(name: str) -> str:
    name = re.sub(r"\b(LIMITED|LTD\.?|PVT\.?|PRIVATE)\b", " ", str(name), flags=re.I)
    return re.sub(r"\s+", " ", name).strip(" .-")


def symbol_candidates(symbol: str) -> list[str]:
    """'RELIANCE' / 'RELIANCE-EQ' / 'RELIANCE.NS' / '500325' -> Yahoo tickers to try, NSE first."""
    s = str(symbol or "").strip().upper()
    if not s or s in {"NAN", "NONE"} or " " in s:
        return []
    if s.endswith(INDIAN_EXCHANGE_SUFFIX):
        base = s[:-3]
        other = ".BO" if s.endswith(".NS") else ".NS"
        return [s, base + other]
    if s.isdigit():  # BSE scrip code
        return [s + ".BO"]
    s = re.sub(r"-(EQ|BE|BZ|SM|ST|BL|IL|T|N\d)$", "", s)
    if not is_symbol_like(s):
        return []
    return [s + ".NS", s + ".BO"]


@st.cache_data(ttl=86400, show_spinner=False)
def search_yahoo_indian(query: str) -> list[str]:
    """Yahoo Finance search, keeping only NSE (.NS) then BSE (.BO) listings."""
    if not query:
        return []
    try:
        quotes = yf.Search(query, max_results=10, news_count=0).quotes
    except Exception:
        return []
    symbols = [q.get("symbol", "") for q in quotes]
    return [s for s in symbols if s.endswith(".NS")] + [s for s in symbols if s.endswith(".BO")]


def indian_candidates(stock_name: str, isin: str, symbol: str):
    """Yield Yahoo tickers to try, cheapest and most reliable first. Search calls happen lazily."""
    seen = set()

    def fresh(items):
        for t in items:
            if t and t not in seen:
                seen.add(t)
                yield t

    isin = str(isin or "").strip().upper()
    if isin in ISIN_TO_YAHOO:
        yield from fresh([ISIN_TO_YAHOO[isin]])
    yield from fresh(symbol_candidates(symbol))
    if not symbol and is_symbol_like(str(stock_name).strip().upper()) and " " not in str(stock_name).strip():
        yield from fresh(symbol_candidates(stock_name))  # e.g. Zerodha P&L puts the NSE symbol in "Symbol"
    if isin:
        yield from fresh(search_yahoo_indian(isin))
    yield from fresh(search_yahoo_indian(clean_company_name(stock_name)))


@st.cache_data(ttl=86400, show_spinner=False)
def first_indian_candidate(stock_name: str, isin: str, symbol: str = "") -> str | None:
    return next(indian_candidates(stock_name, isin, symbol), None)


@st.cache_data(ttl=86400, show_spinner=False)
def resolve_indian_ticker(stock_name: str, isin: str, symbol: str = "") -> str | None:
    """Resolve an ISIN / NSE symbol / company name to a Yahoo Finance ticker that actually has a price."""
    first = None
    for ticker in indian_candidates(stock_name, isin, symbol):
        first = first or ticker
        if get_live_price(ticker) is not None:
            return ticker
    return first


@st.cache_data(ttl=300, show_spinner=False)
def get_live_price(ticker: str) -> float | None:
    """Fetch the latest closing/market price for a single Yahoo Finance ticker."""
    try:
        hist = yf.Ticker(ticker).history(period="5d")
        if not hist.empty:
            close = hist["Close"].dropna()
            if not close.empty:
                return float(close.iloc[-1])
    except Exception:
        pass
    return None


@st.cache_data(ttl=300, show_spinner=False)
def get_live_prices(tickers: tuple[str, ...]) -> dict[str, float | None]:
    """Fetch many tickers in one request (much faster for Indian reports with 100+ scrips)."""
    prices: dict[str, float | None] = {t: None for t in tickers}
    if not tickers:
        return prices
    try:
        data = yf.download(list(tickers), period="5d", progress=False, auto_adjust=False, threads=True)
        close = data["Close"] if "Close" in data else pd.DataFrame()
        if isinstance(close, pd.Series):
            close = close.to_frame(name=tickers[0])
        for t in tickers:
            if t in close.columns:
                s = close[t].dropna()
                if not s.empty:
                    prices[t] = float(s.iloc[-1])
    except Exception:
        pass
    for t in tickers:  # retry stragglers one by one
        if prices[t] is None:
            prices[t] = get_live_price(t)
    return prices


@st.cache_data(ttl=300, show_spinner=False)
def get_usd_inr() -> tuple[float, bool]:
    """Fetch live USD to INR rate."""
    rate = get_live_price("INR=X")
    if rate is not None:
        return rate, True
    return 92.50, False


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
    "Upload your US and/or Indian sold stocks files (Excel or CSV: Groww / Zerodha / custom sheet)",
    type=["xlsx", "csv"],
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
    combined_df = combined_df[combined_df["Market"].isin(market_filter)].copy()

    # Resolve tickers once per unique stock
    combined_df["Ticker"] = None
    us_mask = combined_df["Market"] == "US"
    us_symbols = combined_df.loc[us_mask, "Symbol_Hint"].where(
        combined_df.loc[us_mask, "Symbol_Hint"].ne(""), combined_df.loc[us_mask, "Stock_Name"]
    )
    combined_df.loc[us_mask, "Ticker"] = us_symbols.str.strip().str.upper()

    in_keys = (
        combined_df.loc[~us_mask, ["Stock_Name", "ISIN", "Symbol_Hint"]]
        .fillna("")
        .astype(str)
        .drop_duplicates()
    )
    if not in_keys.empty:
        # Pass 1: cheapest guess per stock (ISIN map / NSE symbol; Yahoo search only if neither exists),
        # then check them all with one batch price request.
        resolve_bar = st.progress(0, text=f"Resolving {len(in_keys)} Indian stocks to NSE/BSE tickers...")
        ticker_map = {}
        for i, key in enumerate(in_keys.itertuples(index=False)):
            ticker_map[tuple(key)] = first_indian_candidate(*key)
            resolve_bar.progress((i + 1) / len(in_keys), text=f"Resolving Indian tickers... {key[0]}")
        resolve_bar.empty()
        guessed = tuple(sorted({t for t in ticker_map.values() if t}))
        with st.spinner("Checking resolved tickers..."):
            guessed_prices = get_live_prices(guessed)
        # Pass 2: for guesses with no price (renamed, merged, BSE-only, wrong map entry), walk every
        # candidate - other exchange, ISIN search, name search - until one has a live price.
        misses = [k for k, t in ticker_map.items() if not t or guessed_prices.get(t) is None]
        if misses:
            with st.spinner(f"Searching Yahoo Finance for {len(misses)} unmatched Indian stock(s)..."):
                for key in misses:
                    ticker_map[key] = resolve_indian_ticker(*key) or ticker_map[key]
        keys = combined_df.loc[~us_mask, ["Stock_Name", "ISIN", "Symbol_Hint"]].fillna("").astype(str)
        combined_df.loc[~us_mask, "Ticker"] = [ticker_map.get(tuple(k)) for k in keys.itertuples(index=False)]

    # Fetch live USD/INR rate
    usd_inr, is_live_fx = get_usd_inr()
    if is_live_fx:
        st.caption(f"Live FX Rate: **1 USD = ₹{usd_inr:,.2f}**")
    else:
        st.warning(f"Could not fetch live USD/INR. Using fallback rate: ₹{usd_inr:,.2f}")

    # Fetch unique ticker prices once, in a single batch request
    valid_tickers = sorted(combined_df["Ticker"].dropna().unique().tolist())
    with st.spinner(f"Fetching live prices for {len(valid_tickers)} unique tickers..."):
        price_cache = get_live_prices(tuple(valid_tickers))

    results = []
    failed_tickers = set()

    for _, row in combined_df.iterrows():
        ticker = row["Ticker"]
        live_price = price_cache.get(ticker) if pd.notna(ticker) and ticker else None

        if live_price is None:
            failed_tickers.add(f"{row['Stock_Name']} ({ticker or 'ticker not found'})")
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
            st.caption("Add the ISIN → Yahoo ticker to ISIN_TO_YAHOO in app.py for any stock that is not found.")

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
