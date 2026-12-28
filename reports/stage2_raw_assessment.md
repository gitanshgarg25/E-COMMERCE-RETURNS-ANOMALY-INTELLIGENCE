# Stage 2: Raw Catalog Data Assessment Report

> All metrics below are computed directly from the 3 real publicly downloaded Myntra catalog files in `data/raw/`.

## 1. Summary Table

| Source File | Raw Rows | Populated Rows | Blank / Dropped Rows | Unique Products | Unique Brands | Median Price (INR) | Max Price (INR) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `myntra_products_gatech.csv` | 2,594 | 2,594 | 0 | 2,594 | 329 | ₹1,899 | ₹10,399 |
| `myntra_catalog_raw.csv` | 15,000 | 1,000 | 14,000 | 959 (1,000 SKUs) | 168 | ₹966 | ₹9,304 |
| `myntra_fashion_catalog.json` | 308 | 308 | 0 | 308 | 75 | ₹944 | ₹17,360 |

## 2. Key Data Quality Issues Discovered in Raw Sources

1. **Trailing empty records (`myntra_catalog_raw.csv`):** 14,000 of 15,000 rows are completely empty (`product_id` is NULL), plus a trailing comma created `Unnamed: 23` (18 non-null overflow cells). Must be filtered and logged in the ETL audit.
2. **HTML markup in product descriptions (`myntra_products_gatech.csv`):** 2,538 of 2,594 rows contain raw `<br>` tags requiring sanitization.
3. **Missing structured attributes across sources:**
   - `myntra_products_gatech.csv` has **0 nulls**, but category must be parsed from the `URL` slug (14 distinct slugs) and `gender` must be derived from product title/URL.
   - `myntra_catalog_raw.csv` populated rows have missing `product_type` (88), `dominant_material` (40), `size_fit` (109), and `actual_color` (66).
   - `myntra_fashion_catalog.json` has no explicit category field (must be classified from `name` + `description` using documented keyword rules), and includes non-apparel items (watches, bags, jewellery, home linen).
4. **Price vs. MRP consistency (`myntra_catalog_raw.csv`):** 0 rows have `variant_price > variant_compare_at_price` (selling price above MRP).
5. **Whitespace in brand strings (`gatech`):** 0 rows have leading/trailing spaces.
6. **Brand normalization:** Exact case-folded check found 499 unique brands across the union of all 3 sources; `Dim_Brand` will standardize casing/whitespace and assign brand tier based on catalog SKU breadth & median selling price.

## 3. Category Distribution — Primary Source (`gatech` URL Slugs)

| URL Category | Product Count |
| :--- | ---: |
| `tops` | 528 |
| `jeans` | 379 |
| `trousers` | 334 |
| `skirts` | 294 |
| `jumpsuit` | 260 |
| `kurta-sets` | 257 |
| `kurtas` | 224 |
| `shorts` | 146 |
| `palazzos` | 86 |
| `kurtis` | 38 |
| `tunics` | 31 |
| `co-ords` | 12 |
| `thermal-tops` | 4 |
| `clothing-set` | 1 |

## 4. Ideal-For / Gender Coverage
- `myntra_catalog_raw.csv`: {'Women': 563, 'Men': 295, 'Girls': 61, 'Boys': 47, 'Unisex': 34}
- `myntra_fashion_catalog.json`: {'Women': 120, 'Men': 111, 'Unisex': 46, 'Boys': 18, 'Girls': 13}
- `myntra_products_gatech.csv`: inferred from `name` / URL slug (primarily Women).

## 5. Harmonization Rules Locked for Stage 3 ETL
- Map all raw categories (`url_cat`, `product_type`, JSON title keywords) into **7 standardized Myntra-style macro categories**:
  1. `Topwear` (Tops, Shirts, T-shirts, Tunics, Thermal Tops)
  2. `Bottomwear` (Jeans, Trousers, Palazzos, Shorts, Skirts, Leggings)
  3. `Ethnic Wear` (Kurtas, Kurta Sets, Kurtis, Lehengas, Sarees, Dupattas, Sherwanis, Nehru Jackets)
  4. `Dresses & Jumpsuits` (Dresses, Jumpsuits, Co-ords, Clothing Sets)
  5. `Footwear` (Shoes, Sneakers, Sandals, Heels, Boots, Flats)
  6. `Accessories & Beauty` (Bags, Watches, Jewellery, Perfumes, Belts, Wallets, Sunglasses)
  7. `Home & Lifestyle` (Bed Linen, Cushion Covers, Towels, Decor, Curtains)
- Keep `raw_category` alongside `category_name` and `sub_category` in `Dim_Product` for full auditability.
- Preserve `source_dataset` column on every row of `Dim_Product` (`gatech_myntra`, `promptcloud_myntra`, `hf_json_myntra`).
- Flag `is_real_catalog = 1` on all real catalog rows.

## 6. Synthetic Event Simulation Scale (Locked for Stage 3)
- **Monitoring Window:** `2025-01-01` to `2025-12-31` (365 full days — supports Daily, WoW, MoM, and Festive/EOSS seasonality).
- **Customers:** 18,000 synthetic Indian customers across 28 real Tier-1/Tier-2/Tier-3 Indian cities & pincodes.
- **Orders:** ~50,000 unique orders (~62,000+ line items — supports robust order-level, unit-level, brand-level, category-level, and pincode-level analysis).
- **Documented Injected Return Anomalies (Ground Truth for Anomaly Detection Validation — hidden from the detector, used only to verify detection recall/precision):**
  - 5 realistic multi-week brand/category/SKU/region operational events (e.g., sizing chart drift, fabric dye/quality batch defect, misleading catalog image mismatch, warehouse wrong-SKU fulfillment error, regional courier damage cluster) — clearly documented in `docs/methodology_and_assumptions.md`.
