import csv
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

RAW = Path("data/raw")
CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}

def parse_ist(r):
    s = r["created_at"]
    if r["source_system"] == "legacy_pos" or s.endswith("Z"):
        dt = datetime.strptime(s.replace("Z", ""), "%Y-%m-%dT%H:%M:%S")
        return dt + timedelta(hours=5, minutes=30)
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")

def main():
    with open(RAW / "orders.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(RAW / "stores.csv", newline="", encoding="utf-8") as f:
        stores = {r["store_id"]: r for r in csv.DictReader(f)}
    with open(RAW / "experiment_assignment.csv", newline="", encoding="utf-8") as f:
        exp = {r["customer_id"]: r["experiment_group"] for r in csv.DictReader(f)}

    # Check duplicate order_ids differences thoroughly
    by_oid = defaultdict(list)
    for r in rows:
        by_oid[r["order_id"]].append(r)

    dup_diff_fields = Counter()
    dup_ts_ist_diff = 0
    dup_city_norm_diff = 0
    dup_max_copies = Counter(len(v) for v in by_oid.values() if len(v) > 1)
    print(f"Duplicate copy counts: {dict(dup_max_copies)}")

    for oid, group in by_oid.items():
        if len(group) == 1:
            continue
        cols = group[0].keys()
        for c in cols:
            vals = set(r[c] for r in group)
            if len(vals) > 1:
                dup_diff_fields[c] += 1
        ist_vals = set(parse_ist(r) for r in group)
        if len(ist_vals) > 1:
            dup_ts_ist_diff += 1
        city_vals = set(CITY_MAP[r["city"].strip().lower()] for r in group)
        if len(city_vals) > 1:
            dup_city_norm_diff += 1

    print(f"Duplicate order_ids differing by raw field: {dict(dup_diff_fields)}")
    print(f"Duplicate order_ids differing by normalized IST timestamp: {dup_ts_ist_diff}")
    print(f"Duplicate order_ids differing by normalized city: {dup_city_norm_diff}")

    # Deduplicate by order_id
    dedup = [group[0] for group in by_oid.values()]
    print(f"Dedup rows: {len(dedup)}")
    # Remove tests
    clean_all = [r for r in dedup if r["is_test"] != "True"]
    print(f"After removing is_test: {len(clean_all)} (removed {len(dedup) - len(clean_all)} unique test rows)")

    # Breakdown by status
    print(f"Status after dedup & no-test: {dict(Counter(r['status'] for r in clean_all))}")

    # Check timestamps on 2026-11-23 and pre-launch nights
    launch = datetime(2026, 9, 28, 0, 0, 0)
    pre_night_by_status = Counter()
    pre_night_by_hour = Counter()
    pre_night_samples = []
    tail_by_date_hour = Counter()
    post_dates = set()
    post_night_dates = set()
    post_night_non_enabled = Counter()
    store_night_orders = Counter()

    delivered_map = {}
    for r in clean_all:
        dt = parse_ist(r)
        if r["status"] == "DELIVERED":
            delivered_map[r["order_id"]] = (r, dt)
        if dt >= datetime(2026, 11, 22, 0, 0, 0):
            tail_by_date_hour[(dt.strftime("%Y-%m-%d"), dt.hour)] += 1
        if dt < launch and dt.hour < 4:
            pre_night_by_status[r["status"]] += 1
            pre_night_by_hour[dt.hour] += 1
            if len(pre_night_samples) < 5:
                pre_night_samples.append((r["order_id"], r["status"], dt.isoformat(), r["store_id"], stores[r["store_id"]]["night_enabled"]))
        if dt >= launch:
            post_dates.add(dt.strftime("%Y-%m-%d"))
            if r["status"] == "DELIVERED" and dt.hour < 4:
                post_night_dates.add(dt.strftime("%Y-%m-%d"))
                store_night_orders[(r["store_id"], dt.strftime("%Y-%m-%d"))] += 1
                if stores[r["store_id"]]["night_enabled"] != "True":
                    post_night_non_enabled[r["store_id"]] += 1

    print(f"\nPre-launch hour<4 IST by status: {dict(pre_night_by_status)}")
    print(f"Pre-launch hour<4 IST by hour: {dict(sorted(pre_night_by_hour.items()))}")
    print(f"Pre-launch hour<4 samples: {pre_night_samples}")

    print(f"\nPost-launch unique dates (all statuses): {len(post_dates)} ({min(post_dates)} to {max(post_dates)})")
    print(f"Post-launch unique NIGHT dates (delivered hour<4): {len(post_night_dates)} ({min(post_night_dates)} to {max(post_night_dates)})")
    print(f"Post-launch delivered night orders at night_enabled=False stores: {dict(post_night_non_enabled)}")
    print(f"Tail dates >= 2026-11-22 hour counts (first 15): {sorted(tail_by_date_hour.items())}")

    # Check refund timestamp vs parent order timestamp
    ref_time_diffs = []
    ref_same_night_flip = 0
    ref_same_period_flip = 0
    ref_city_diff = 0
    ref_gmv_eq_parent = 0
    ref_gmv_lt_parent = 0
    ref_gmv_gt_parent = 0
    for r in clean_all:
        if r["status"] == "REFUNDED":
            pid = r["order_id"].replace("-R", "")
            pr, pdt = delivered_map[pid]
            rdt = parse_ist(r)
            diff_h = (rdt - pdt).total_seconds() / 3600.0
            ref_time_diffs.append(diff_h)
            if (rdt.hour < 4) != (pdt.hour < 4):
                ref_same_night_flip += 1
            if (rdt >= launch) != (pdt >= launch):
                ref_same_period_flip += 1
            if CITY_MAP[r["city"].strip().lower()] != CITY_MAP[pr["city"].strip().lower()]:
                ref_city_diff += 1
            rg = abs(float(r["gmv"]))
            pg = float(pr["gmv"])
            if abs(rg - pg) < 0.02:
                ref_gmv_eq_parent += 1
            elif rg < pg:
                ref_gmv_lt_parent += 1
            else:
                ref_gmv_gt_parent += 1

    print(f"\nRefund analysis (unique refunds={len(ref_time_diffs)}):")
    print(f"  time diff hours: min={min(ref_time_diffs):.2f}, max={max(ref_time_diffs):.2f}")
    print(f"  night/day flip vs parent: {ref_same_night_flip}")
    print(f"  pre/post launch flip vs parent: {ref_same_period_flip}")
    print(f"  city diff vs parent: {ref_city_diff}")
    print(f"  |refund_gmv| vs parent_gmv: equal={ref_gmv_eq_parent}, partial(<)={ref_gmv_lt_parent}, greater(>)={ref_gmv_gt_parent}")

    # Check delivery_fee and promo_code by period, night/day, and experiment group
    fee_ct = Counter()
    promo_ct = Counter()
    for r in clean_all:
        if r["status"] != "DELIVERED":
            continue
        dt = parse_ist(r)
        period = "post" if dt >= launch else "pre"
        tod = "night" if dt.hour < 4 else "day"
        grp = exp[r["customer_id"]]
        fee_ct[(period, tod, grp, r["delivery_fee"])] += 1
        promo_ct[(period, tod, grp, r["promo_code"])] += 1

    print("\nDelivery fee by (period, tod, exp_group, fee):")
    for k, v in sorted(fee_ct.items()):
        print(f"  {k}: {v}")
    print("\nPromo code by (period, tod, exp_group, promo):")
    for k, v in sorted(promo_ct.items()):
        print(f"  {k}: {v}")

    # Check promised_minutes by (period, tod)
    pm_ct = Counter()
    for r in clean_all:
        if r["status"] != "DELIVERED":
            continue
        dt = parse_ist(r)
        period = "post" if dt >= launch else "pre"
        tod = "night" if dt.hour < 4 else "day"
        pm_ct[(period, tod, r["promised_minutes"])] += 1
    print("\nPromised minutes by (period, tod, promised_minutes):")
    for k, v in sorted(pm_ct.items()):
        print(f"  {k}: {v}")

    # Check store_night order distribution (night_enabled stores over 56 vs 57 nights)
    ne_stores = [sid for sid, s in stores.items() if s["night_enabled"] == "True"]
    print(f"\nNight-enabled stores: {len(ne_stores)}")
    for sid in ne_stores:
        n23 = store_night_orders[(sid, "2026-11-23")]
        if n23 > 0:
            print(f"  {sid} on 2026-11-23 00-04: {n23}")
    zero_sn_56 = 0
    for d_off in range(56):
        d = (launch + timedelta(days=d_off)).strftime("%Y-%m-%d")
        for sid in ne_stores:
            if store_night_orders[(sid, d)] == 0:
                zero_sn_56 += 1
    zero_sn_57 = zero_sn_56 + sum(1 for sid in ne_stores if store_night_orders[(sid, "2026-11-23")] == 0)
    print(f"Zero-order store-nights in 56 nights (Sep 28 - Nov 22): {zero_sn_56} / {56*len(ne_stores)}")
    print(f"Zero-order store-nights in 57 nights (Sep 28 - Nov 23): {zero_sn_57} / {57*len(ne_stores)}")

    # Check store-level delivered night orders per city for week 9-16
    sn_by_city = defaultdict(list)
    for d_off in range(57):
        d = (launch + timedelta(days=d_off)).strftime("%Y-%m-%d")
        for sid in ne_stores:
            sn_by_city[stores[sid]["city"]].append(store_night_orders[(sid, d)])
    for c, vals in sorted(sn_by_city.items()):
        print(f"  City {c}: store-nights(57d)={len(vals)}, min={min(vals)}, avg={sum(vals)/len(vals):.2f}, zeros={sum(1 for x in vals if x==0)}")

    # Check legacy_pos timestamp conversion midnight flips
    raw_utc_night_to_day = 0
    raw_utc_day_to_night = 0
    for r in clean_all:
        if r["source_system"] == "legacy_pos":
            utc_dt = datetime.strptime(r["created_at"].replace("Z", ""), "%Y-%m-%dT%H:%M:%S")
            ist_dt = utc_dt + timedelta(hours=5, minutes=30)
            if utc_dt.hour < 4 and ist_dt.hour >= 4:
                raw_utc_night_to_day += 1
            if utc_dt.hour >= 4 and ist_dt.hour < 4:
                raw_utc_day_to_night += 1
    print(f"\nTimezone shift impact on clean legacy_pos rows:")
    print(f"  Misclassified as NIGHT in UTC, actually DAY in IST: {raw_utc_night_to_day}")
    print(f"  Misclassified as DAY in UTC, actually NIGHT in IST: {raw_utc_day_to_night}")

if __name__ == "__main__":
    main()
