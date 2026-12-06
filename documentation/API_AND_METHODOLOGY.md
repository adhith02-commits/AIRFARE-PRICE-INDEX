# APIx — Technical Architecture, Index Methodology & Compliance Guide

**Team:** Binary Beasts | **Event:** Smart India Hackathon 2026 | **Problem Statement:** SIH26056  
**Institutional Context:** Ministry of Statistics and Programme Implementation (MoSPI), Government of India  

## 1. Index Formulation
APIx tracks high-frequency domestic economy airfare movements across 5 standardized advance booking horizons:
- `1–3 days` (weight 12%)
- `4–7 days` (weight 18%)
- `8–14 days` (weight 25%)
- `15–30 days` (weight 28%)
- `31–60 days` (weight 17%)

For route $i$ on day $t$:
$$\text{Route Index}_{i,t} = \left(\frac{\text{Comparable Fare}_{i,t}}{\text{Comparable Fare}_{i,0}}\right) \times 100$$

Both **tax-inclusive** (`total_fare`) and **tax-exclusive** (`base_fare`) indices are computed separately.

National aggregation supports:
1. **Weighted Arithmetic**: $\sum_{i} w_i \cdot \text{Route Index}_{i,t}$, where $\sum w_i = 1.0$.
2. **Weighted Geometric (Jevons)**: $\prod_{i} (\text{Route Index}_{i,t})^{w_i}$.

## 2. Outlier & Exclusion Audit Trail
Records are never silently deleted. The Pandas/NumPy cleaner validates currency (`INR`), decomposition (`base + taxes + charges ≈ total`), duplicates (`sha256` hash), and statistical outliers (IQR and $|z| > 3.0$). Rejected observations are recorded in `excluded_quotes` with review actions (`approve` / `reject`) in the Admin Console.

## 3. Compliance Policy for External Collection
- Checks `/robots.txt` prior to any external request.
- Applies exponential back-off and configurable RPM throttling.
- Immediately halts collection on HTTP 403/429 or CAPTCHA markers without attempting bypass.
- Live airline/OTA adapters remain marked `pending_live_permission` until authorized API keys are configured.

