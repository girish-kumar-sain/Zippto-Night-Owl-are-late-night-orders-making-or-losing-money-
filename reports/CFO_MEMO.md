# Zippto Night Owl — 1-Page CFO Decision Memo

**TO:** Chief Financial Officer, VP Growth  
**FROM:** Data Analytics  
**DATE:** 23 November 2026 (Week 16 Close)  
**RE:** Should Zippto Keep, Fix, or Shut Down Midnight Delivery (00:00–04:00 IST)?  
**LIVE DASHBOARD:** https://8nj4czvbyzyfcmykxjz55q.streamlit.app/  
**REPO:** https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-

---

## Decision: **Conditional Keep — End Free Delivery & Consolidate Low-Density Hubs**

Do **not** shut down Night Owl blindly, and do **not** keep free delivery. End the ₹0 delivery-fee waiver immediately (restore ₹25; test ₹35 or ₹399 free-delivery MOV), **protect Bengaluru & Mumbai** (right-sizing Mumbai hubs), and **consolidate Gurugram & Hyderabad from 4 to 2 night hubs** (or pause them if 15-min SLA slips).

> **Bottom line:** Flips 8-week night contribution margin from **−₹6.32L** (−₹41.1L/yr) to an estimated **+₹3.24L to +₹6.62L** (+₹21.0L to +₹43.0L/yr, under 20%–0% hub-consolidation churn).

| Night CM / Order | Variable CM / Order | 8-Wk Night Total CM | Free-Deliv W16 Lift | Daytime Habit Spillover |
| :---: | :---: | :---: | :---: | :---: |
| **−₹21.52** | **+₹48.71** (+₹61.99 @ ₹25) | **−₹6.32L** (83.8% GGN+HYD) | **−0.03%** (from +36.6% W9) | **+0.033 ord** (p = 0.275, NS) |

---

## Three Pieces of Evidence

1. **Nights burn cash because of store density, not broken order economics.**  
   Every night order contributes **+₹48.71 before fixed store cost** (+₹61.99 in the ₹25-fee control group: ₹113.71 net rev − ₹58 rider − ₹7 packaging). The ₹2,300/store-night fixed cost (₹20.61L across 896 store-nights, 0 empty) drives the entire −₹6.32L loss. **83.8% of losses come from Hyderabad (−₹52.14/ord, 22.6 ord/store-night) and Gurugram (−₹50.65/ord, 23.4).** Bengaluru (45.0/store-night, −₹1.77/ord; `SBEN01` already **+₹0.25/ord**) and Mumbai (40.1/store-night, −₹9.41/ord) sit near or **above the ₹25-fee breakeven of ~37.1 orders/store-night**.

2. **Free delivery destroys margin and its demand lift evaporated.**  
   Across 42,000 randomized users (SRM p = 0.339; 100% fee compliance), free delivery lifted night orders/user by **+14.85%** over 8 weeks (p = 1.7e−10), but **cut variable CM by −₹12.48/user (−31.0%, p = 5.5e−48)** and total Day+Night variable CM by **−₹7.47/user (p = 0.020)**. Weekly lift shows **severe novelty decay** (−4.26 pp/wk, p = 0.0022, R² = 0.815): **+36.6% (W9) → +27.2% (W10) → +12.1% (W11) → +7.5% (W15, NS) → −0.03% (W16, p = 0.994)**. Full-price control orders grew gently from 3,334/wk to 3,539/wk.

3. **Growth's daytime habit-building thesis is NOT supported by data.**  
   Night users did not order more during the day pre-launch (3.45 vs 3.40, p = 0.130) or post-launch (3.44 vs 3.44, p = 0.960). Within-user DiD shows a slight negative shift (−0.053 ord, p = 0.089 — mild substitution risk for 2+ night orderers). Experimentally, daytime spillover is zero within noise (+0.033 ord/user, 95% CI [−0.026, +0.091], p = 0.275; CUPED p = 0.112).

---

## Quantified Options (8-Week Projected Night CM at Control Pace, 42k Users)

| Option | Hubs | Fee | Bengaluru | Mumbai | Gurugram | Hyderabad | 8-Wk Total CM | Annualized |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Status Quo (W9–W16 actual) | 16 | 50% ₹0 | −₹17.8k | −₹84.4k | −₹265.4k | −₹263.9k | **−₹6.32L** | −₹41.1L |
| A. End Free Delivery Only | 16 | ₹25 | +₹72.6k | −₹9.1k | −₹222.5k | −₹209.3k | **−₹3.68L** | −₹23.9L |
| B. End Waiver + 2 Hubs/City* | 8 | ₹25 | +₹330.2k | +₹248.5k | +₹35.1k | +₹48.3k | **+₹6.62L** | +₹43.0L |
| C. Conservative (20% churn)* | 8 | ₹25 | +₹212.5k | +₹147.3k | −₹23.4k | −₹12.9k | **+₹3.24L** | +₹21.0L |
| **D. Recommended Hybrid (4/3/2/2)** | **11** | **₹25** | **+₹72.6k** | **+₹119.7k** | **+₹35.1k** | **+₹48.3k** | **+₹2.76L** | **+₹17.9L** |

*\*Row B assumes 100% demand retained across consolidated catchments; Row C stress-tests 20% distance-churn. Row D preserves 4 BLR hubs for SLA safety.*

---

## Key Risks & 30-Day Guardrails

- **Hub-consolidation SLA & churn:** Doubling catchment in GGN/HYD risks breaching the 15-min promise (currently 80.3% on-time vs 66.6% day at 10-min). *Mitigation:* Pilot 4→2 consolidation for 4 weeks; rollback if on-time % falls below 72% or refunds exceed 3.5%.
- **Shared rider pool (SUTVA):** Experiment arms share night riders/stores (actual delivery times matched: 12.51 vs 12.52 min). Ending the waiver removes interference.
- **Refund-margin sensitivity:** Deducting 22% goods margin on refunded GMV lowers night CM/order by ₹2.84 (to −₹24.36) — conclusions unchanged.
- **Next 30 days:** (1) End ₹0 fee waiver immediately; (2) A/B test ₹35 night fee or ₹399 MOV (cuts breakeven from 37 → 32 ord/store-night); (3) Consolidate GGN/HYD 4→2 and MUM 4→3; (4) Exit GGN/HYD nights only if consolidated hubs still miss 37 ord/store-night after 4 weeks.
