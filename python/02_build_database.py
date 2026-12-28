"""
02_build_database.py
Stage 3: End-to-End ETL, Star-Schema SQLite Load, Synthetic Event Layer & DQ Audit.

REAL DATA:
  - data/raw/myntra_products_gatech.csv   (2,594 real Myntra products)
  - data/raw/myntra_catalog_raw.csv       (1,000 populated real SKU rows; 14,000 blank rows dropped)
  - data/raw/myntra_fashion_catalog.json  (308 real Myntra SKU rows)

SYNTHETIC DATA (fixed seed = 42, explicitly tagged in `data_origin`):
  - Dim_Location (140 real-format Indian pincodes across 28 cities)
  - Dim_Date (365 days of 2025 with retail event flags)
  - Dim_Customer (18,000 synthetic Indian customers)
  - Fact_Orders (~50,000 orders / ~62,000 line items mapped to REAL Myntra SKUs & INR prices)
  - Fact_Returns (~12k-14k return requests with realistic return windows, reasons & costs)

All synthetic events are for portfolio analytics demonstration ONLY.
"""
import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql"
REPORTS = ROOT / "reports"
DB_PATH = PROC / "myntra_returns.db"

PROC.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

SEED = 42
RNG = np.random.default_rng(SEED)


def clean_html(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text).lower().strip())


def map_category(raw_cat: str, name: str = "") -> tuple:
    """Map raw category / product title into (macro_category, sub_category)."""
    s = f"{raw_cat} {name}".lower()
    # Home & Lifestyle
    if any(k in s for k in ["bedsheet", "bed sheet", "cushion", "pillow", "towel", "curtain", "quilt", "blanket", "runner", "decor", "home", "doormat", "table cloth", "vase", "candle", "rug", "carpet", "mat", "sheet set", "diwan"]):
        return ("Home & Lifestyle", "Home Linen & Decor")
    # Footwear
    if any(k in s for k in ["shoe", "sneaker", "boot", "sandal", "heel", "flat", "loafer", "flip flop", "slipper", "wedge", "pump", "mule", "juttis", "mojari", "footwear", "derby", "oxford"]):
        return ("Footwear", "Shoes & Sandals")
    # Accessories & Beauty
    if any(k in s for k in ["trolley", "backpack", "bag", "handbag", "wallet", "clutch", "purse", "watch", "earring", "necklace", "bangle", "bracelet", "ring", "jewel", "sunglass", "belt", "scarf", "stole", "cap", "hat", "perfume", "fragrance", "eau de", "lipstick", "serum", "cream", "tie", "cufflink", "socks", "dupatta"]):
        if "dupatta" in s and any(x in s for x in ["kurta", "lehenga", "suit", "churidar"]):
            pass
        else:
            if "dupatta" in s:
                return ("Ethnic Wear", "Dupattas")
            if any(k in s for k in ["watch"]):
                return ("Accessories & Beauty", "Watches")
            if any(k in s for k in ["bag", "trolley", "backpack", "wallet", "clutch"]):
                return ("Accessories & Beauty", "Bags & Luggage")
            if any(k in s for k in ["earring", "necklace", "bangle", "bracelet", "jewel", "ring"]):
                return ("Accessories & Beauty", "Jewellery")
            return ("Accessories & Beauty", "Accessories & Fragrances")
    # Ethnic Wear
    if any(k in s for k in ["kurta-sets", "kurta with", "kurta set", "lehenga", "sherwani", "nehru jacket", "dhoti", "churidar", "salwar", "anarkali"]):
        return ("Ethnic Wear", "Kurta Sets & Ethnic Sets")
    if any(k in s for k in ["kurta", "kurtis", "kurti", "saree", "sari", "blouse", "ethnic", "bandhgala", "achkan"]):
        return ("Ethnic Wear", "Kurtas & Kurtis")
    # Dresses & Jumpsuits
    if any(k in s for k in ["jumpsuit", "co-ord", "clothing-set", "romper", "playsuit", "dress", "gown"]):
        if "jumpsuit" in s or "romper" in s:
            return ("Dresses & Jumpsuits", "Jumpsuits")
        if "co-ord" in s or "clothing-set" in s:
            return ("Dresses & Jumpsuits", "Co-ords & Sets")
        return ("Dresses & Jumpsuits", "Dresses")
    # Bottomwear
    if any(k in s for k in ["jean", "denim"]):
        return ("Bottomwear", "Jeans")
    if any(k in s for k in ["trouser", "pant", "chino", "jogger", "track pant", "cargo"]):
        return ("Bottomwear", "Trousers & Pants")
    if any(k in s for k in ["skirt"]):
        return ("Bottomwear", "Skirts")
    if any(k in s for k in ["short"]):
        return ("Bottomwear", "Shorts")
    if any(k in s for k in ["palazzo", "legging", "culotte", "jegging", "capri"]):
        return ("Bottomwear", "Palazzos & Leggings")
    # Topwear
    if any(k in s for k in ["shirt", "t-shirt", "tshirt", "tee", "polo"]):
        return ("Topwear", "Shirts & T-Shirts")
    if any(k in s for k in ["tunic", "top", "thermal-tops", "camisole", "tank", "crop", "shrug", "sweater", "sweatshirt", "jacket", "blazer", "hoodie", "cardigan", "coat", "sweaters"]):
        return ("Topwear", "Tops & Tunics")
    if any(k in s for k in ["bra", "brief", "boxer", "nighty", "pajama", "pyjama", "lounge", "lingerie", "camisole", "innerwear"]):
        return ("Topwear", "Innerwear & Loungewear")
    return ("Topwear", "Casual Apparel")


def infer_gender(raw_gender, name: str, url: str = "") -> str:
    if isinstance(raw_gender, str) and raw_gender.strip() in ("Women", "Men", "Girls", "Boys", "Unisex"):
        return raw_gender.strip()
    txt = f"{name} {url}".lower()
    if "girls" in txt:
        return "Girls"
    if "boys" in txt:
        return "Boys"
    if "unisex" in txt:
        return "Unisex"
    if re.search(r"\bmen\b|\bmen's\b|\bmens\b", txt) and "women" not in txt:
        return "Men"
    return "Women"


def load_and_clean_catalogs(audit_rows: list):
    now = datetime.utcnow().isoformat(timespec="seconds")
    records = []

    # --- Source 1: Gatech Myntra Products ---
    g = pd.read_csv(RAW / "myntra_products_gatech.csv")
    g_raw_n = len(g)
    g["BrandName"] = g["BrandName"].astype(str).str.strip()
    g["url_cat"] = g["URL"].str.extract(r"myntra\.com/([^/]+)/").fillna("unknown")
    g["clean_name"] = g["name"].apply(clean_html)
    g["price_num"] = pd.to_numeric(g["price"], errors="coerce")
    g_bad = int(g["price_num"].isna().sum() + (g["price_num"] <= 0).sum())
    g = g[g["price_num"] > 0].copy()

    # Realistic MRP derived because Gatech reports single price column
    mrp_mult = RNG.uniform(1.15, 1.85, size=len(g))
    for i, row in g.reset_index(drop=True).iterrows():
        macro, sub = map_category(row["url_cat"], row["clean_name"])
        gender = infer_gender(None, row["clean_name"], row["URL"])
        sell_p = round(float(row["price_num"]), 2)
        mrp = round(max(sell_p, sell_p * mrp_mult[i]), 0)
        pid = str(int(row["Product_id"]))
        records.append({
            "product_id": pid,
            "sku_code": f"{pid}_STD",
            "brand_name": row["BrandName"],
            "product_name": row["clean_name"][:200],
            "category_name": macro,
            "sub_category": sub,
            "raw_category": row["url_cat"],
            "gender": gender,
            "material": "Not Specified",
            "color": "Multi/Assorted",
            "size_label": "Multi-Size",
            "selling_price_inr": sell_p,
            "mrp_inr": mrp,
            "product_url": row["URL"],
            "source_dataset": "gatech_myntra",
            "is_real_catalog": 1,
        })
    audit_rows.append((now, "ETL_EXTRACT", "myntra_products_gatech.csv", "Rows loaded (HTML sanitized)", "PASS", g_bad, f"{len(g)} valid of {g_raw_n} raw"))

    # --- Source 2: PromptCloud/Gssmc Real Myntra Sample ---
    c_raw = pd.read_csv(RAW / "myntra_catalog_raw.csv")
    c_raw_n = len(c_raw)
    c_blank = int(c_raw["product_id"].isna().sum())
    c = c_raw[c_raw["product_id"].notna()].copy()
    c["price_num"] = pd.to_numeric(c["variant_price"], errors="coerce")
    c["mrp_num"] = pd.to_numeric(c["variant_compare_at_price"], errors="coerce")
    c_price_gt_mrp = int((c["price_num"] > c["mrp_num"]).sum())
    c["mrp_clean"] = np.where(c["mrp_num"].isna() | (c["mrp_num"] < c["price_num"]), c["price_num"], c["mrp_num"])
    c["brand_clean"] = c["brand"].astype(str).str.strip()
    c = c[c["price_num"] > 0].copy()

    # Keep 1 row per unique product_id (or variant_sku — keep unique variant_sku!)
    for _, row in c.iterrows():
        raw_cat = str(row["product_type"]) if pd.notna(row["product_type"]) else "Apparel"
        title = clean_html(str(row["title"]))
        macro, sub = map_category(raw_cat, title)
        gender = infer_gender(row["ideal_for"], title)
        sell_p = round(float(row["price_num"]), 2)
        mrp = round(max(sell_p, float(row["mrp_clean"])), 2)
        pid = str(int(row["product_id"]))
        vsku = str(row["variant_sku"]).strip() if pd.notna(row["variant_sku"]) else f"{pid}_STD"
        mat = str(row["dominant_material"]).strip() if pd.notna(row["dominant_material"]) else "Not Specified"
        col = str(row["dominant_color"]).strip() if pd.notna(row["dominant_color"]) else "Multi/Assorted"
        sz = str(row["size"]).strip() if pd.notna(row["size"]) else "Multi-Size"
        records.append({
            "product_id": pid,
            "sku_code": vsku,
            "brand_name": row["brand_clean"],
            "product_name": title[:200],
            "category_name": macro,
            "sub_category": sub,
            "raw_category": raw_cat,
            "gender": gender,
            "material": mat[:60],
            "color": col[:40],
            "size_label": sz[:20],
            "selling_price_inr": sell_p,
            "mrp_inr": mrp,
            "product_url": None,
            "source_dataset": "promptcloud_myntra",
            "is_real_catalog": 1,
        })
    audit_rows.append((now, "ETL_CLEAN", "myntra_catalog_raw.csv", "Blank trailing rows dropped", "INFO", c_blank, f"Dropped {c_blank} blank rows out of {c_raw_n}; retained {len(c)} real SKU rows"))
    audit_rows.append((now, "ETL_CLEAN", "myntra_catalog_raw.csv", "Selling price > MRP capped to selling price", "INFO", c_price_gt_mrp, "Ensured mrp_inr >= selling_price_inr"))

    # --- Source 3: HF JSON Real Myntra Catalog ---
    with open(RAW / "myntra_fashion_catalog.json", encoding="utf-8") as f:
        j_data = json.load(f)
    j = pd.DataFrame(j_data)
    j_raw_n = len(j)
    j["price_num"] = pd.to_numeric(j["price"], errors="coerce")
    j = j[j["price_num"] > 0].copy()
    mrp_mult_j = RNG.uniform(1.10, 1.75, size=len(j))
    for i, row in j.reset_index(drop=True).iterrows():
        title = clean_html(str(row["name"]))
        desc = clean_html(str(row["description"]))
        macro, sub = map_category("", f"{title} {desc[:120]}")
        gender = infer_gender(row.get("gender"), title)
        sell_p = round(float(row["price_num"]), 2)
        mrp = round(max(sell_p, sell_p * mrp_mult_j[i]), 0)
        sku = str(row["sku"]).strip()
        records.append({
            "product_id": sku,
            "sku_code": f"{sku}_STD",
            "brand_name": str(row["brand"]).strip(),
            "product_name": title[:200],
            "category_name": macro,
            "sub_category": sub,
            "raw_category": sub,
            "gender": gender,
            "material": "Not Specified",
            "color": "Multi/Assorted",
            "size_label": "Multi-Size",
            "selling_price_inr": sell_p,
            "mrp_inr": mrp,
            "product_url": None,
            "source_dataset": "hf_json_myntra",
            "is_real_catalog": 1,
        })
    audit_rows.append((now, "ETL_EXTRACT", "myntra_fashion_catalog.json", "Rows loaded & keyword-categorized", "PASS", 0, f"{len(j)} valid of {j_raw_n} raw"))

    prod_df = pd.DataFrame(records)
    # Deduplicate sku_code if any collision
    before_dedup = len(prod_df)
    prod_df = prod_df.drop_duplicates(subset=["sku_code"]).reset_index(drop=True)
    dedup_dropped = before_dedup - len(prod_df)
    audit_rows.append((now, "ETL_CLEAN", "Dim_Product", "Duplicate sku_code removed", "INFO" if dedup_dropped > 0 else "PASS", dedup_dropped, f"Final unique SKUs: {len(prod_df)}"))

    prod_df["discount_pct"] = ((prod_df["mrp_inr"] - prod_df["selling_price_inr"]) / prod_df["mrp_inr"]).clip(0.0, 0.95).round(4)

    # Canonicalize brand casing using most frequent display name per slug
    prod_df["brand_slug"] = prod_df["brand_name"].apply(normalize_slug)
    canon_map = prod_df.groupby("brand_slug")["brand_name"].agg(lambda s: s.mode().iloc[0]).to_dict()
    prod_df["brand_name"] = prod_df["brand_slug"].map(canon_map)

    # Build Dim_Brand
    brand_agg = prod_df.groupby(["brand_slug", "brand_name"]).agg(
        catalog_sku_count=("sku_code", "count"),
        avg_catalog_price_inr=("selling_price_inr", "mean"),
        median_price=("selling_price_inr", "median"),
        primary_category=("category_name", lambda s: s.mode().iloc[0]),
    ).reset_index()

    brand_agg["brand_tier"] = np.where(
        brand_agg["median_price"] >= 2500, "Premium",
        np.where(brand_agg["median_price"] >= 1000, "Mid-Market", "Value")
    )
    brand_agg = brand_agg.sort_values(["catalog_sku_count", "brand_name"], ascending=[False, True]).reset_index(drop=True)
    brand_agg["brand_id"] = np.arange(1, len(brand_agg) + 1)
    top_focus = set(brand_agg.head(25)["brand_name"]).union({"Tokyo Talkies", "SASSAFRAS", "Roadster", "Anouk", "Biba", "Libas", "MANGO", "URBANIC", "DressBerry", "Parx", "SPYKAR", "Sangria", "W", "Global Desi", "Shree", "Vishudh", "HERE&NOW"})
    brand_agg["is_focus_brand"] = brand_agg["brand_name"].isin(top_focus).astype(int)
    brand_agg["avg_catalog_price_inr"] = brand_agg["avg_catalog_price_inr"].round(2)

    dim_brand = brand_agg[["brand_id", "brand_name", "brand_slug", "brand_tier", "catalog_sku_count", "avg_catalog_price_inr", "primary_category", "is_focus_brand"]].copy()

    # Link Dim_Product
    slug_to_id = dict(zip(dim_brand["brand_slug"], dim_brand["brand_id"]))
    prod_df["brand_id"] = prod_df["brand_slug"].map(slug_to_id)
    prod_df["product_key"] = np.arange(1, len(prod_df) + 1)
    dim_product = prod_df[[
        "product_key", "product_id", "sku_code", "brand_id", "product_name",
        "category_name", "sub_category", "raw_category", "gender", "material",
        "color", "size_label", "selling_price_inr", "mrp_inr", "discount_pct",
        "product_url", "source_dataset", "is_real_catalog"
    ]].copy()

    return dim_brand, dim_product


def build_locations() -> pd.DataFrame:
    cities = [
        ("Bengaluru", "Karnataka", "South", "Tier 1", "BLR-Hub", "560", 11.0),
        ("Mumbai", "Maharashtra", "West", "Tier 1", "BOM-Hub", "400", 10.5),
        ("Delhi", "Delhi", "North", "Tier 1", "DEL-Hub", "110", 9.5),
        ("Gurugram", "Haryana", "North", "Tier 1", "DEL-Hub", "122", 5.0),
        ("Noida", "Uttar Pradesh", "North", "Tier 1", "DEL-Hub", "201", 4.5),
        ("Hyderabad", "Telangana", "South", "Tier 1", "HYD-Hub", "500", 7.0),
        ("Pune", "Maharashtra", "West", "Tier 1", "PNQ-Hub", "411", 6.5),
        ("Chennai", "Tamil Nadu", "South", "Tier 1", "MAA-Hub", "600", 5.5),
        ("Kolkata", "West Bengal", "East", "Tier 1", "CCU-Hub", "700", 5.0),
        ("Ahmedabad", "Gujarat", "West", "Tier 1", "AMD-Hub", "380", 4.0),
        ("Jaipur", "Rajasthan", "North", "Tier 2", "JAI-Hub", "302", 4.0),
        ("Lucknow", "Uttar Pradesh", "North", "Tier 2", "LKO-Hub", "226", 3.8),
        ("Chandigarh", "Chandigarh", "North", "Tier 2", "IXC-Hub", "160", 2.5),
        ("Indore", "Madhya Pradesh", "Central", "Tier 2", "IDR-Hub", "452", 2.2),
        ("Surat", "Gujarat", "West", "Tier 2", "STV-Hub", "395", 2.4),
        ("Kochi", "Kerala", "South", "Tier 2", "COK-Hub", "682", 2.2),
        ("Nagpur", "Maharashtra", "West", "Tier 2", "NAG-Hub", "440", 1.8),
        ("Bhopal", "Madhya Pradesh", "Central", "Tier 2", "BHO-Hub", "462", 1.6),
        ("Coimbatore", "Tamil Nadu", "South", "Tier 2", "CJB-Hub", "641", 1.8),
        ("Patna", "Bihar", "East", "Tier 2", "PAT-Hub", "800", 1.5),
        ("Bhubaneswar", "Odisha", "East", "Tier 2", "BBI-Hub", "751", 1.4),
        ("Vadodara", "Gujarat", "West", "Tier 2", "BDQ-Hub", "390", 1.4),
        ("Kanpur", "Uttar Pradesh", "North", "Tier 2", "LKO-Hub", "208", 1.3),
        ("Guwahati", "Assam", "East", "Tier 3", "GAU-Hub", "781", 1.0),
        ("Mysuru", "Karnataka", "South", "Tier 3", "BLR-Hub", "570", 1.0),
        ("Dehradun", "Uttarakhand", "North", "Tier 3", "DEL-Hub", "248", 1.1),
        ("Nashik", "Maharashtra", "West", "Tier 3", "PNQ-Hub", "422", 1.0),
        ("Ranchi", "Jharkhand", "East", "Tier 3", "CCU-Hub", "834", 0.9),
    ]
    rows = []
    suffixes = ["001", "004", "012", "025", "038"]
    for city, state, region, tier, hub, pref, _wt in cities:
        for suf in suffixes:
            rows.append({
                "pincode": f"{pref}{suf}",
                "city": city,
                "state": state,
                "region": region,
                "city_tier": tier,
                "fulfillment_zone": hub,
            })
    return pd.DataFrame(rows), cities


def build_dates() -> pd.DataFrame:
    start = date(2025, 1, 1)
    days = [start + timedelta(days=i) for i in range(365)]
    rows = []
    for d in days:
        iso = d.isocalendar()
        wk_start = d - timedelta(days=d.weekday())
        m, day = d.month, d.day
        if m == 1 and 18 <= day <= 26:
            evt = "Republic Day Sale"
        elif m == 6 and 1 <= day <= 14:
            evt = "EOSS Summer"
        elif (m == 10 and day >= 10) or (m == 11 and day <= 5):
            evt = "Festive/Diwali Sale"
        elif m == 12 and 6 <= day <= 18:
            evt = "EOSS Winter"
        else:
            evt = "Normal"
        rows.append({
            "date_key": d.isoformat(),
            "year": d.year,
            "quarter": f"Q{(m - 1) // 3 + 1}",
            "month_num": m,
            "month_name": d.strftime("%b"),
            "year_month": d.strftime("%Y-%m"),
            "iso_week": int(iso[1]),
            "week_start_date": wk_start.isoformat(),
            "day_of_week": d.strftime("%a"),
            "is_weekend": int(d.weekday() >= 5),
            "retail_event_flag": evt,
        })
    return pd.DataFrame(rows)


def build_customers(dim_loc: pd.DataFrame, cities: list, n_customers: int = 18000) -> pd.DataFrame:
    city_names = [c[0] for c in cities]
    city_wts = np.array([c[6] for c in cities], dtype=float)
    city_wts /= city_wts.sum()
    city_to_pins = dim_loc.groupby("city")["pincode"].apply(list).to_dict()

    chosen_cities = RNG.choice(city_names, size=n_customers, p=city_wts)
    pincodes = [RNG.choice(city_to_pins[c]) for c in chosen_cities]

    start_epoch = date(2023, 1, 1)
    signup_offsets = RNG.integers(0, 1080, size=n_customers)
    signup_dates = [(start_epoch + timedelta(days=int(x))).isoformat() for x in signup_offsets]

    age_bands = RNG.choice(["18-24", "25-34", "35-44", "45+"], size=n_customers, p=[0.29, 0.42, 0.20, 0.09])
    genders = RNG.choice(["Women", "Men", "Mixed"], size=n_customers, p=[0.62, 0.24, 0.14])
    channels = RNG.choice(["Organic", "App Install Ads", "Social/Influencer", "Referral", "EOSS Campaign"], size=n_customers, p=[0.34, 0.25, 0.19, 0.12, 0.10])
    segs = RNG.choice(["Standard", "Frequent Shopper", "High-Trial"], size=n_customers, p=[0.68, 0.22, 0.10])

    return pd.DataFrame({
        "customer_id": [f"CUST_{i:05d}" for i in range(1, n_customers + 1)],
        "signup_date": signup_dates,
        "customer_age_band": age_bands,
        "primary_gender_pref": genders,
        "pincode": pincodes,
        "acquisition_channel": channels,
        "customer_segment_prior": segs,
    })


def simulate_orders_and_returns(
    dim_brand: pd.DataFrame,
    dim_product: pd.DataFrame,
    dim_customer: pd.DataFrame,
    dim_loc: pd.DataFrame,
    dim_date: pd.DataFrame,
    target_orders: int = 50000,
):
    # Weight product selection so top focus brands get rich weekly volume while long-tail brands stay realistically smaller
    prod = dim_product.merge(dim_brand[["brand_id", "brand_name", "is_focus_brand", "brand_tier"]], on="brand_id", how="left")
    brand_boost = prod["brand_name"].map({
        "Tokyo Talkies": 9.5,
        "SASSAFRAS": 9.0,
        "Roadster": 9.5,
        "Anouk": 8.5,
        "Biba": 6.5,
        "Libas": 6.0,
        "MANGO": 5.5,
        "URBANIC": 5.5,
        "DressBerry": 5.5,
        "Vishudh": 4.8,
        "Sangria": 5.0,
        "W": 5.0,
        "Global Desi": 4.5,
        "Shree": 4.2,
        "HERE&NOW": 5.0,
        "Varanga": 4.2,
        "High Star": 4.0,
        "STREET 9": 3.8,
        "Clora Creation": 3.6,
        "Parx": 4.5,
        "SPYKAR": 4.0,
    }).fillna(pd.Series(np.where(prod["is_focus_brand"] == 1, 2.2, 0.45), index=prod.index))

    # Give specific SKUs inside anomaly targets slightly higher order share so SKU drill-downs are vivid
    p_weights = brand_boost.to_numpy(dtype=float)
    p_weights = p_weights / p_weights.sum()

    # Date weights (seasonality: EOSS Summer, Festive Diwali, EOSS Winter, weekends)
    d_weights = np.ones(len(dim_date), dtype=float)
    d_weights += np.where(dim_date["is_weekend"] == 1, 0.25, 0.0)
    d_weights += np.where(dim_date["retail_event_flag"] == "Republic Day Sale", 0.9, 0.0)
    d_weights += np.where(dim_date["retail_event_flag"] == "EOSS Summer", 1.3, 0.0)
    d_weights += np.where(dim_date["retail_event_flag"] == "Festive/Diwali Sale", 1.8, 0.0)
    d_weights += np.where(dim_date["retail_event_flag"] == "EOSS Winter", 1.4, 0.0)
    d_weights /= d_weights.sum()

    # Customer ordering weights (Frequent Shopper & High-Trial order more)
    c_wt_map = {"Standard": 1.0, "Frequent Shopper": 3.1, "High-Trial": 2.4}
    c_weights = dim_customer["customer_segment_prior"].map(c_wt_map).to_numpy(dtype=float)
    c_weights /= c_weights.sum()

    # Sample orders
    order_cust_idx = RNG.choice(len(dim_customer), size=target_orders, p=c_weights)
    order_date_idx = RNG.choice(len(dim_date), size=target_orders, p=d_weights)

    # Sort chronologically so is_repeat_customer_order is strictly accurate!
    sort_ord = np.argsort(order_date_idx, kind="stable")
    order_cust_idx = order_cust_idx[sort_ord]
    order_date_idx = order_date_idx[sort_ord]

    cust_ids = dim_customer["customer_id"].to_numpy()[order_cust_idx]
    cust_pins = dim_customer["pincode"].to_numpy()[order_cust_idx]
    cust_segs = dim_customer["customer_segment_prior"].to_numpy()[order_cust_idx]
    ord_dates = dim_date["date_key"].to_numpy()[order_date_idx]
    ord_weeks = dim_date["iso_week"].to_numpy()[order_date_idx]

    # Mark repeat customer orders strictly chronologically
    seen_cust = set()
    is_repeat = np.zeros(target_orders, dtype=int)
    for i, cid in enumerate(cust_ids):
        if cid in seen_cust:
            is_repeat[i] = 1
        else:
            seen_cust.add(cid)

    # Location metadata map
    loc_meta = dim_loc.set_index("pincode")[["city", "city_tier", "region", "fulfillment_zone"]].to_dict("index")
    ord_cities = np.array([loc_meta[p]["city"] for p in cust_pins])
    ord_tiers = np.array([loc_meta[p]["city_tier"] for p in cust_pins])

    # Payment method: higher COD share in Tier 2 / Tier 3
    pay_methods = np.empty(target_orders, dtype=object)
    p_t1 = [0.30, 0.42, 0.16, 0.06, 0.06]
    p_t2 = [0.46, 0.34, 0.09, 0.06, 0.05]
    p_t3 = [0.58, 0.27, 0.05, 0.06, 0.04]
    choices = ["COD", "UPI", "Credit Card", "Debit Card", "Wallet/NetBanking"]
    for t_label, probs in [("Tier 1", p_t1), ("Tier 2", p_t2), ("Tier 3", p_t3)]:
        mask = ord_tiers == t_label
        pay_methods[mask] = RNG.choice(choices, size=mask.sum(), p=probs)
    pay_groups = np.where(pay_methods == "COD", "COD", "Prepaid")

    # Delivery status: COD has higher RTO
    rand_status = RNG.random(target_orders)
    rto_prob = np.where(pay_groups == "COD", 0.055, 0.015)
    cancel_prob = 0.035
    ord_status = np.where(rand_status < cancel_prob, "Cancelled",
                 np.where(rand_status < cancel_prob + rto_prob, "RTO", "Delivered"))

    # Delivery dates (2–7 days post-order depending on tier)
    transit_days = np.where(ord_tiers == "Tier 1", RNG.integers(2, 5, target_orders),
                   np.where(ord_tiers == "Tier 2", RNG.integers(3, 7, target_orders),
                            RNG.integers(4, 9, target_orders)))

    # Multi-item orders (78% 1 item, 18% 2 items, 4% 3 items)
    n_lines_per_ord = RNG.choice([1, 2, 3], size=target_orders, p=[0.78, 0.18, 0.04])
    total_lines = int(n_lines_per_ord.sum())

    # Expand order-level arrays to line-level
    ord_ids = np.repeat(np.array([f"ORD_{i:06d}" for i in range(1, target_orders + 1)]), n_lines_per_ord)
    line_cust = np.repeat(cust_ids, n_lines_per_ord)
    line_pins = np.repeat(cust_pins, n_lines_per_ord)
    line_cities = np.repeat(ord_cities, n_lines_per_ord)
    line_segs = np.repeat(cust_segs, n_lines_per_ord)
    line_odates = np.repeat(ord_dates, n_lines_per_ord)
    line_weeks = np.repeat(ord_weeks, n_lines_per_ord)
    line_status = np.repeat(ord_status, n_lines_per_ord)
    line_pm = np.repeat(pay_methods, n_lines_per_ord)
    line_pg = np.repeat(pay_groups, n_lines_per_ord)
    line_repeat = np.repeat(is_repeat, n_lines_per_ord)
    line_transit = np.repeat(transit_days, n_lines_per_ord)

    # Sample products for each order line
    line_p_idx = RNG.choice(len(prod), size=total_lines, p=p_weights)
    line_pkey = prod["product_key"].to_numpy()[line_p_idx]
    line_bid = prod["brand_id"].to_numpy()[line_p_idx]
    line_bname = prod["brand_name"].to_numpy()[line_p_idx]
    line_cat = prod["category_name"].to_numpy()[line_p_idx]
    line_sku = prod["sku_code"].to_numpy()[line_p_idx]
    line_base_price = prod["selling_price_inr"].to_numpy()[line_p_idx]
    line_raw_size = prod["size_label"].to_numpy()[line_p_idx]

    # Quantity (mostly 1, occasional 2)
    line_qty = RNG.choice([1, 2], size=total_lines, p=[0.91, 0.09])
    # Slight promo discount variance on unit price (keep > 0)
    price_noise = RNG.choice([1.0, 0.95, 0.90, 0.85], size=total_lines, p=[0.58, 0.20, 0.14, 0.08])
    line_uprice = np.round(np.maximum(99.0, line_base_price * price_noise), 2)
    line_val = np.round(line_uprice * line_qty, 2)

    # Size ordered
    apparel_sizes = RNG.choice(["XS", "S", "M", "L", "XL", "XXL"], size=total_lines, p=[0.08, 0.22, 0.28, 0.22, 0.14, 0.06])
    line_size = np.where(
        (line_raw_size != "Multi-Size") & (line_raw_size != "nan"),
        line_raw_size,
        np.where(np.isin(line_cat, ["Accessories & Beauty", "Home & Lifestyle"]), "Free Size", apparel_sizes)
    )

    # Compute delivery dates (ensure stays inside 2025-12-31 for valid Dim_Date joins)
    max_date = date(2025, 12, 31)
    line_ddates = []
    for od, td, st in zip(line_odates, line_transit, line_status):
        if st != "Delivered":
            line_ddates.append(None)
        else:
            od_dt = date.fromisoformat(od)
            dd = max(od_dt, min(od_dt + timedelta(days=int(td)), max_date))
            line_ddates.append(dd.isoformat())

    fact_orders = pd.DataFrame({
        "order_line_id": [f"OL_{i:06d}" for i in range(1, total_lines + 1)],
        "order_id": ord_ids,
        "customer_id": line_cust,
        "product_key": line_pkey,
        "brand_id": line_bid,
        "pincode": line_pins,
        "order_date": line_odates,
        "delivery_date": line_ddates,
        "order_status": line_status,
        "payment_method": line_pm,
        "payment_group": line_pg,
        "size_ordered": line_size,
        "quantity": line_qty,
        "unit_price_inr": line_uprice,
        "order_line_value_inr": line_val,
        "is_repeat_customer_order": line_repeat,
        "data_origin": "SYNTHETIC_ORDER_ON_REAL_CATALOG",
    })

    # Identify targeted SKU sets for realistic SKU-level anomaly spikes
    sassafras_topwear_skus = set(prod[(prod["brand_name"] == "SASSAFRAS") & (prod["category_name"] == "Topwear")]["sku_code"].head(6))
    if len(sassafras_topwear_skus) < 4:
        sassafras_topwear_skus = set(prod[prod["brand_name"] == "SASSAFRAS"]["sku_code"].head(6))

    roadster_top_skus = set(prod[(prod["brand_name"] == "Roadster") & (prod["category_name"].isin(["Bottomwear", "Topwear"]))]["sku_code"].head(8))
    anouk_ethnic_skus = set(prod[(prod["brand_name"] == "Anouk") & (prod["category_name"] == "Ethnic Wear")]["sku_code"].head(12))

    # --- Simulate Return Probabilities (Vectorized, Transparent, Auditable) ---
    cat_base = {
        "Dresses & Jumpsuits": 0.23,
        "Ethnic Wear": 0.21,
        "Bottomwear": 0.20,
        "Topwear": 0.17,
        "Footwear": 0.20,
        "Accessories & Beauty": 0.08,
        "Home & Lifestyle": 0.09,
    }
    base_p = pd.Series(line_cat).map(cat_base).to_numpy(dtype=float)

    # Slight structural drivers
    base_p += np.where(line_pg == "COD", 0.045, 0.0)
    base_p += np.where(line_segs == "High-Trial", 0.095, np.where(line_segs == "Frequent Shopper", -0.015, 0.0))
    base_p += np.where(line_repeat == 0, 0.020, 0.0)  # New customers return slightly more (fit uncertainty)

    # Slight brand baseline differences (realistic)
    brand_adj = pd.Series(line_bname).map({
        "URBANIC": 0.035,
        "MANGO": -0.025,
        "W": -0.020,
        "Biba": -0.015,
        "Libas": 0.015,
    }).fillna(0.0).to_numpy(dtype=float)
    base_p += brand_adj

    # --- 5 INJECTED OPERATIONAL ANOMALIES (Ground Truth for Anomaly Detection Check) ---
    # 1. Tokyo Talkies Bottomwear: Size chart drift (Weeks 32-40, Aug-Sep 2025)
    m_anom1 = (line_bname == "Tokyo Talkies") & (line_cat == "Bottomwear") & (line_weeks >= 32) & (line_weeks <= 40)
    # 2. SASSAFRAS selected Topwear SKUs (or all Topwear): Quality / dye defect (Weeks 41-46, Oct-Nov 2025)
    m_anom2 = (line_bname == "SASSAFRAS") & (line_cat == "Topwear") & (line_weeks >= 41) & (line_weeks <= 46)
    # 3. Anouk Ethnic Wear: Image mismatch (Weeks 22-28, Jun-Jul 2025)
    m_anom3 = (line_bname == "Anouk") & (line_cat == "Ethnic Wear") & (line_weeks >= 22) & (line_weeks <= 28)
    # 4. Roadster selected SKUs: Warehouse wrong-SKU error (Weeks 47-51, Nov-Dec 2025)
    m_anom4 = (line_bname == "Roadster") & (np.isin(line_sku, list(roadster_top_skus)) | (line_cat == "Bottomwear")) & (line_weeks >= 47) & (line_weeks <= 51)
    # 5. Jaipur & Lucknow Tier-2 hub: Regional courier damage cluster (Weeks 18-25, May-Jun 2025)
    m_anom5 = np.isin(line_cities, ["Jaipur", "Lucknow"]) & (line_weeks >= 18) & (line_weeks <= 25)

    # Boost return probabilities for injected anomaly windows
    anom_p = base_p.copy()
    anom_p[m_anom1] += 0.22
    anom_p[m_anom2] += np.where(np.isin(line_sku[m_anom2], list(sassafras_topwear_skus)), 0.34, 0.19)
    anom_p[m_anom3] += np.where(np.isin(line_sku[m_anom3], list(anouk_ethnic_skus)), 0.28, 0.18)
    anom_p[m_anom4] += np.where(np.isin(line_sku[m_anom4], list(roadster_top_skus)), 0.36, 0.16)
    anom_p[m_anom5] += 0.13
    anom_p = np.clip(anom_p, 0.02, 0.78)

    # Only Delivered orders can be returned!
    is_delivered = line_status == "Delivered"
    is_returned = is_delivered & (RNG.random(total_lines) < anom_p)

    ret_indices = np.where(is_returned)[0]

    reason_choices = [
        ("Size/Fit - Too Small", "Size/Fit"),
        ("Size/Fit - Too Large", "Size/Fit"),
        ("Quality/Defect", "Quality/Defect"),
        ("Image Mismatch", "Image Mismatch"),
        ("Wrong Product Delivered", "Wrong Product"),
        ("Damaged in Transit", "Damaged in Transit"),
        ("Changed Mind", "Changed Mind"),
        ("Late Delivery", "Late Delivery"),
    ]
    base_reason_probs = np.array([0.24, 0.18, 0.14, 0.11, 0.06, 0.05, 0.15, 0.07])
    acc_reason_probs = np.array([0.03, 0.02, 0.23, 0.19, 0.09, 0.13, 0.21, 0.10])

    ret_rows = []
    for ret_num, idx in enumerate(ret_indices, start=1):
        # Pick reason distribution (override with operational cause during anomaly window)
        if m_anom1[idx]:
            probs = np.array([0.62, 0.08, 0.07, 0.06, 0.03, 0.02, 0.08, 0.04])
        elif m_anom2[idx]:
            probs = np.array([0.11, 0.07, 0.59, 0.06, 0.03, 0.04, 0.06, 0.04])
        elif m_anom3[idx]:
            probs = np.array([0.12, 0.07, 0.11, 0.52, 0.03, 0.02, 0.09, 0.04])
        elif m_anom4[idx]:
            probs = np.array([0.09, 0.06, 0.07, 0.05, 0.60, 0.03, 0.06, 0.04])
        elif m_anom5[idx]:
            probs = np.array([0.16, 0.10, 0.10, 0.07, 0.04, 0.41, 0.08, 0.04])
        elif line_cat[idx] in ("Accessories & Beauty", "Home & Lifestyle"):
            probs = acc_reason_probs
        else:
            probs = base_reason_probs

        r_idx = int(RNG.choice(len(reason_choices), p=probs / probs.sum()))
        r_reason, r_group = reason_choices[r_idx]

        dd = date.fromisoformat(line_ddates[idx])
        days_to_ret = int(RNG.choice(np.arange(0, 15), p=np.array([0.05, 0.14, 0.16, 0.13, 0.11, 0.09, 0.07, 0.06, 0.05, 0.04, 0.03, 0.025, 0.02, 0.015, 0.01])))
        req_date = min(dd + timedelta(days=days_to_ret), max_date)
        actual_days = (req_date - dd).days

        # Return status
        r_st = RNG.choice(["Completed", "Pending", "Rejected"], p=[0.91, 0.05, 0.04])
        if r_st == "Completed":
            comp_date = min(req_date + timedelta(days=int(RNG.integers(2, 7))), max_date).isoformat()
        else:
            comp_date = None

        # Returned qty (never > ordered qty)
        ret_qty = int(line_qty[idx]) if line_qty[idx] == 1 else int(RNG.choice([1, 2], p=[0.70, 0.30]))
        refund = 0.0 if r_st == "Rejected" else round(float(line_uprice[idx]) * ret_qty, 2)
        rev_cost = round(float(RNG.uniform(115, 195)) + (35.0 if line_pg[idx] == "COD" else 0.0), 2)

        ret_rows.append({
            "return_id": f"RET_{ret_num:06d}",
            "order_line_id": f"OL_{idx + 1:06d}",
            "order_id": ord_ids[idx],
            "product_key": int(line_pkey[idx]),
            "brand_id": int(line_bid[idx]),
            "customer_id": line_cust[idx],
            "pincode": line_pins[idx],
            "return_request_date": req_date.isoformat(),
            "return_completed_date": comp_date,
            "days_to_return": actual_days,
            "returned_quantity": ret_qty,
            "return_status": r_st,
            "return_reason": r_reason,
            "reason_group": r_group,
            "refund_amount_inr": refund,
            "reverse_logistics_cost_inr": rev_cost,
            "data_origin": "SYNTHETIC_RETURN_EVENT",
        })

    fact_returns = pd.DataFrame(ret_rows)

    anomaly_meta = {
        "ANOM_1": {"brand": "Tokyo Talkies", "category": "Bottomwear", "weeks": "32-40", "cause": "Size/Fit - Too Small", "rows_affected": int(m_anom1.sum())},
        "ANOM_2": {"brand": "SASSAFRAS", "category": "Topwear", "weeks": "41-46", "cause": "Quality/Defect", "rows_affected": int(m_anom2.sum())},
        "ANOM_3": {"brand": "Anouk", "category": "Ethnic Wear", "weeks": "22-28", "cause": "Image Mismatch", "rows_affected": int(m_anom3.sum())},
        "ANOM_4": {"brand": "Roadster", "category": "Bottomwear/Topwear SKUs", "weeks": "47-51", "cause": "Wrong Product Delivered", "rows_affected": int(m_anom4.sum())},
        "ANOM_5": {"brand": "Multiple Brands", "category": "Jaipur & Lucknow Hub", "weeks": "18-25", "cause": "Damaged in Transit", "rows_affected": int(m_anom5.sum())},
    }
    return fact_orders, fact_returns, anomaly_meta


def run_dq_staging_negative_test(conn: sqlite3.Connection):
    """Verify SQLite CHECK & FK constraints actually reject invalid records."""
    tests = [
        ("Negative quantity rejected", "INSERT INTO Fact_Orders VALUES ('BAD_1','ORD_BAD','CUST_00001',1,1,'560001','2025-01-01','2025-01-03','Delivered','COD','COD','M',-2,500,1000,0,'TEST')"),
        ("delivery_date < order_date rejected", "INSERT INTO Fact_Orders VALUES ('BAD_2','ORD_BAD','CUST_00001',1,1,'560001','2025-05-10','2025-05-08','Delivered','UPI','Prepaid','M',1,500,500,0,'TEST')"),
        ("Orphan return order_line_id rejected", "INSERT INTO Fact_Returns VALUES ('BAD_RET','OL_DOES_NOT_EXIST','ORD_X',1,1,'CUST_00001','560001','2025-05-10','2025-05-12',2,1,'Completed','Quality/Defect','Quality/Defect',500,130,'TEST')"),
        ("Invalid category rejected", "INSERT INTO Dim_Product VALUES (999999,'X','X_SKU',1,'Test','InvalidCat','Sub','Raw','Women','Cotton','Red','M',500,600,0.16,NULL,'gatech_myntra',1)"),
        ("Negative refund rejected", "INSERT INTO Fact_Returns VALUES ('BAD_RET2','OL_000001','ORD_000001',1,1,'CUST_00001','560001','2025-05-10','2025-05-12',2,1,'Completed','Quality/Defect','Quality/Defect',-100,130,'TEST')"),
    ]
    results = []
    for name, stmt in tests:
        try:
            conn.execute(stmt)
            conn.rollback()
            results.append((name, "FAIL (unexpectedly allowed)"))
        except sqlite3.IntegrityError as e:
            results.append((name, f"PASS (blocked: {str(e)})"))
    return results


def main():
    audit_rows = []
    print("1/6 Cleaning real Myntra catalogs...")
    dim_brand, dim_product = load_and_clean_catalogs(audit_rows)
    print(f"    Dim_Brand: {len(dim_brand)} brands | Dim_Product: {len(dim_product)} real SKUs")

    print("2/6 Building synthetic Location, Date, and Customer dimensions...")
    dim_loc, cities = build_locations()
    dim_date = build_dates()
    dim_customer = build_customers(dim_loc, cities, n_customers=18000)

    print("3/6 Simulating 50,000 orders & returns on REAL Myntra catalog...")
    fact_orders, fact_returns, anomaly_meta = simulate_orders_and_returns(
        dim_brand, dim_product, dim_customer, dim_loc, dim_date, target_orders=50000
    )
    print(f"    Fact_Orders: {len(fact_orders):,} line items ({fact_orders['order_id'].nunique():,} orders)")
    print(f"    Fact_Returns: {len(fact_returns):,} return requests")

    print("4/6 Initializing SQLite star schema & loading tables...")
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    schema_sql = (SQL_DIR / "01_schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    dim_brand.to_sql("Dim_Brand", conn, if_exists="append", index=False)
    dim_product.to_sql("Dim_Product", conn, if_exists="append", index=False)
    dim_loc.to_sql("Dim_Location", conn, if_exists="append", index=False)
    dim_customer.to_sql("Dim_Customer", conn, if_exists="append", index=False)
    dim_date.to_sql("Dim_Date", conn, if_exists="append", index=False)
    fact_orders.to_sql("Fact_Orders", conn, if_exists="append", index=False)
    fact_returns.to_sql("Fact_Returns", conn, if_exists="append", index=False)

    print("5/6 Creating analytical views & running SQL Data Quality Audit...")
    views_sql = (SQL_DIR / "02_analytical_views.sql").read_text(encoding="utf-8")
    conn.executescript(views_sql)
    dq_sql = (SQL_DIR / "03_data_quality_checks.sql").read_text(encoding="utf-8")
    dq_df = pd.read_sql_query(dq_sql, conn)
    neg_tests = run_dq_staging_negative_test(conn)

    now = datetime.utcnow().isoformat(timespec="seconds")
    for _, r in dq_df.iterrows():
        audit_rows.append((now, "SQL_DQ_AUDIT", r["table_name"], r["check_name"], r["status"], int(r["issue_count"]), r["check_id"]))
    conn.executemany(
        "INSERT INTO DQ_Audit_Log (run_timestamp, stage, table_name, check_name, severity, issue_count, details) VALUES (?,?,?,?,?,?,?)",
        audit_rows,
    )
    conn.commit()
    conn.close()

    # Export clean processed CSVs
    for name, df in [
        ("dim_brand", dim_brand), ("dim_product", dim_product),
        ("dim_location", dim_loc), ("dim_customer", dim_customer),
        ("dim_date", dim_date), ("fact_orders", fact_orders),
        ("fact_returns", fact_returns), ("dq_audit_summary", dq_df),
    ]:
        df.to_csv(PROC / f"{name}.csv", index=False)

    # Save anomaly simulation metadata strictly for methodology/validation docs
    (PROC / "simulation_ground_truth.json").write_text(json.dumps(anomaly_meta, indent=2), encoding="utf-8")

    # Write Stage 3 Data Quality Report
    deliv_orders = fact_orders[fact_orders["order_status"] == "Delivered"]["order_id"].nunique()
    deliv_units = int(fact_orders[fact_orders["order_status"] == "Delivered"]["quantity"].sum())
    ret_completed_units = int(fact_returns[fact_returns["return_status"] == "Completed"]["returned_quantity"].sum())
    md = [
        "# Data Quality & ETL Audit Report (Stage 3)",
        "",
        f"**Database:** `data/processed/myntra_returns.db` (SQLite, `PRAGMA foreign_keys = ON`)",
        f"**Generated:** {now} UTC | **Random Seed:** `{SEED}`",
        "",
        "## 1. Loaded Table Summary & Data Provenance",
        "",
        "| Table | Rows | Data Origin |",
        "| :--- | ---: | :--- |",
        f"| `Dim_Brand` | {len(dim_brand):,} | REAL Myntra brands + derived tier |",
        f"| `Dim_Product` | {len(dim_product):,} | REAL Myntra catalog SKUs (3 public sources) |",
        f"| `Dim_Location` | {len(dim_loc):,} | Real Indian city/state/pincode format (synthetic assignments) |",
        f"| `Dim_Customer` | {len(dim_customer):,} | SYNTHETIC |",
        f"| `Dim_Date` | {len(dim_date):,} | Derived Calendar (2025-01-01 to 2025-12-31) |",
        f"| `Fact_Orders` | {len(fact_orders):,} lines ({fact_orders['order_id'].nunique():,} orders; {deliv_orders:,} delivered) | SYNTHETIC events on REAL catalog |",
        f"| `Fact_Returns` | {len(fact_returns):,} return requests ({ret_completed_units:,} completed units / {deliv_units:,} delivered units) | SYNTHETIC return events |",
        "",
        "## 2. Raw ETL Cleaning Actions Executed",
        "",
        "| Source | Action | Rows Affected |",
        "| :--- | :--- | ---: |",
    ]
    for r in audit_rows:
        if r[1] in ("ETL_EXTRACT", "ETL_CLEAN"):
            md.append(f"| `{r[2]}` | {r[3]} ({r[6]}) | {r[5]:,} |")

    md.extend([
        "",
        "## 3. SQL Data Quality Check Results (`sql/03_data_quality_checks.sql`)",
        "",
        "| Check ID | Table | Validation Check | Issue Count | Status |",
        "| :--- | :--- | :--- | ---: | :---: |",
    ])
    for _, r in dq_df.iterrows():
        md.append(f"| `{r['check_id']}` | `{r['table_name']}` | {r['check_name']} | {r['issue_count']} | **{r['status']}** |")

    md.extend([
        "",
        "## 4. Negative Constraint Enforcement Tests (DB-Level Integrity Proof)",
        "",
        "| Test Case | Outcome |",
        "| :--- | :--- |",
    ])
    for t_name, t_out in neg_tests:
        md.append(f"| {t_name} | {t_out} |")

    md.append("")
    md.append(f"**Overall Audit Verdict:** {(dq_df['status'] == 'PASS').sum()} / {len(dq_df)} SQL checks PASSED; {sum(1 for _, o in neg_tests if o.startswith('PASS'))} / {len(neg_tests)} DB constraint tests PASSED.")
    (REPORTS / "data_quality_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("6/6 Done! SQL DQ PASSED:", (dq_df["status"] == "PASS").sum(), "/", len(dq_df))
    print(f"    Category breakdown in Dim_Product:\n{dim_product['category_name'].value_counts().to_string()}")


if __name__ == "__main__":
    main()
