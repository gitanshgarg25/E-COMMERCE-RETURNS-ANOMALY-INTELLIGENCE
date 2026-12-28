# Stage 1: Dataset Documentation & Lineage

> **Analytical Transparency Notice**
> No public dataset from Myntra contains real customer-level transactional orders, pincodes, COD/prepaid payment tags, or SKU-level return reasons (these are confidential business records).
> Therefore, this project uses a **Hybrid Real + Clearly Labeled Synthetic** architecture:
> - **REAL DATA:** Publicly scraped Myntra product catalog records (`product_id`, `brand`, `category`, `title/name`, `price`/`MRP`, `size`, `material`, `gender`, `color`, `URL`).
> - **SYNTHETIC DATA (to be generated in Stage 3 with fixed random seed):** Customer profiles, Indian cities/pincodes, order transactions, delivery dates, payment methods (COD vs. Prepaid), return requests/statuses/dates, and return reasons (`Size/Fit`, `Quality/Defect`, `Image Mismatch`, `Wrong Product Delivered`, `Changed Mind`, etc.).
>
> **All simulated findings are for analytical methodology demonstration only and MUST NEVER be presented as actual Myntra operational metrics.**

---

## 1. Candidate Public Datasets Evaluated

| Dataset | Source | Real vs. Synthetic | Coverage | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Myntra Products (`gatech-scheller-ai-in-business/myntra-products`)** | HuggingFace (`assignment_1_data.csv`) | **Real** Myntra product catalog | 2,594 unique products, 329 brands, 14 URL categories, 0 nulls | **SELECTED (Primary Catalog)** |
| **Myntra E-commerce Sample (`Gssmc/myntra_dataset`)** | HuggingFace (`marketing_sample_for_myntra_com-ecommerce__20190601_20190831__15k_data.csv`) | **Real** Myntra scraped sample (PromptCloud) | 15,000 raw rows, **1,000 populated** SKU-variant rows (959 products, 168 brands; 14,000 blank rows) | **SELECTED (Secondary SKU/Size Enrichment — after cleaning)** |
| **Myntra Fashion Products JSON (`alexkstern/myntra_fashion_dataset`)** | HuggingFace (`myntra_fashion_products_free_dataset.json`) | **Real** Myntra catalog JSON | 308 unique SKUs, 75 brands, Men/Women/Unisex/Kids | **SELECTED (Supplementary Gender/Brand Diversity)** |
| Olist Brazilian E-Commerce (Kaggle) | Kaggle (requires login/API key) | Real orders (~100k) | Multi-category, Brazil | Not used (no brand, no return status/reason, no COD, login-gated) |
| theLook eCommerce (BigQuery) | Google BigQuery | Synthetic | Fashion orders + `returned_at` | Not used (missing `return_reason` & `payment_method`; fully synthetic) |
| UCI Online Retail II | UCI / Kaggle | Real UK giftware invoices | Cancellations (`C` prefix) | Not used (no brand/category/reason/delivery date; non-fashion) |

---

## 2. Raw Files Downloaded (`data/raw/`)

| Local File | Source URL | Raw Size | Notes |
| :--- | :--- | :--- | :--- |
| `data/raw/myntra_products_gatech.csv` | `https://huggingface.co/datasets/gatech-scheller-ai-in-business/myntra-products/resolve/main/assignment_1_data.csv` | ~1.3 MB | 2,594 populated rows, 6 columns (`URL`, `Product_id`, `BrandName`, `price`, `name`, `description`). Category derivable from Myntra URL slug. |
| `data/raw/myntra_catalog_raw.csv` | `https://huggingface.co/datasets/Gssmc/myntra_dataset/resolve/main/marketing_sample_for_myntra_com-ecommerce__20190601_20190831__15k_data.csv` | ~1.8 MB | 15,000 rows in CSV (**14,000 completely empty rows** to audit and drop during Stage 3 cleaning; 1,000 real populated variant SKU rows with `size`, `variant_sku`, `variant_price`, `variant_compare_at_price`, `dominant_material`, `product_type`, `ideal_for`, `size_fit`). |
| `data/raw/myntra_fashion_catalog.json` | `https://huggingface.co/datasets/alexkstern/myntra_fashion_dataset/resolve/main/myntra_fashion_products_free_dataset.json` | ~314 KB | 308 real SKU items (`name`, `sku`, `mpn`, `price`, `in_stock`, `currency`, `brand`, `description`, `images`, `gender`). |

---

## 3. Required Project Fields: Real vs. Synthetic Mapping

| Required Field | Available in Real Catalog? | Source / Plan |
| :--- | :--- | :--- |
| `product_id` / `variant_sku` | **Yes (Real)** | From the 3 Myntra catalog files |
| `brand` | **Yes (Real)** | Real Myntra brands (e.g., Tokyo Talkies, SASSAFRAS, Roadster, Anouk, Biba, Libas, MANGO, Parx, SPYKAR) |
| `category` / `product_type` | **Yes (Real)** | URL slug (`gatech`), `product_type` (`Gssmc`), derived from title/URL (`JSON`) |
| `price` / `MRP` | **Yes (Real)** | Real INR prices (`variant_price`, `variant_compare_at_price`, `price`) |
| `size` / `material` / `gender` | **Partial (Real)** | Full in `Gssmc`; `gender` in `JSON`; derivable/imputed & documented where missing |
| `order_id` | **No (Synthetic)** | Generated in Stage 3 (reproducible seed) |
| `customer_id` | **No (Synthetic)** | Generated in Stage 3 with realistic repeat-order distribution |
| `order_date` / `delivery_date` | **No (Synthetic)** | Generated in Stage 3 (12-month daily timeline with seasonality) |
| `return_date` / `return_status` | **No (Synthetic)** | Generated in Stage 3 with realistic return windows (0–15 days post-delivery) |
| `return_reason` | **No (Synthetic)** | Generated in Stage 3 (`Size/Fit`, `Quality/Defect`, `Image Mismatch`, `Wrong Product Delivered`, `Damaged in Transit`, `Changed Mind`, `Late Delivery`) |
| `payment_method` | **No (Synthetic)** | Generated in Stage 3 (`COD` vs `Prepaid` split: UPI, Card, NetBanking/Wallet) |
| `customer_location` / `pincode` | **No (Synthetic)** | Generated in Stage 3 (real Indian Tier 1/2/3 cities, states, regions, and 6-digit pincode prefixes) |
| `quantity` / `order_value` | **No (Synthetic)** | Generated in Stage 3 grounded in real catalog `price` |

*(Plus intentional, documented data-quality edge cases in a separate staging test or raw audit check so Stage 3 SQL/Python validation checks catch real anomalies rather than only clean rows.)*

---

## 4. Environment & Reproducibility
- Python virtual environment: `.venv` (Python 3.9.6)
- Installed packages: `pandas`, `numpy`, `scipy`, `matplotlib`, `seaborn`, `openpyxl`, `requests`
- Database engine: `sqlite3` (zero-config, portable, ships with macOS & Python)
