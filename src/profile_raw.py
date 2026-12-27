import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

RAW = Path("data/raw")

def profile():
    print("=== ORDERS.CSV ===")
    rows = []
    with open(RAW / "orders.csv", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        for r in reader:
            rows.append(r)
    print(f"Columns: {cols}")
    print(f"Total raw rows: {len(rows)}")

    # Missing values
    nulls = Counter()
    for r in rows:
        for c in cols:
            if r[c] == "" or r[c] is None:
                nulls[c] += 1
    print(f"Empty/null counts: {dict(nulls)}")

    # Exact duplicate rows
    row_tuples = [tuple(r[c] for c in cols) for r in rows]
    exact_dups = len(row_tuples) - len(set(row_tuples))
    print(f"Exact duplicate rows: {exact_dups}")

    # Duplicate order_ids
    oid_counts = Counter(r["order_id"] for r in rows)
    dup_oids = {k: v for k, v in oid_counts.items() if v > 1}
    print(f"Unique order_ids: {len(oid_counts)}, order_ids appearing >1: {len(dup_oids)}, extra rows: {sum(v-1 for v in dup_oids.values())}")

    # Check if any dup_oids have differing columns
    by_oid = defaultdict(list)
    for r in rows:
        if r["order_id"] in dup_oids:
            by_oid[r["order_id"]].append(tuple(r[c] for c in cols))
    diff_oids = [k for k, vals in by_oid.items() if len(set(vals)) > 1]
    print(f"Duplicate order_ids with differing rows: {len(diff_oids)}")
    if diff_oids:
        for k in diff_oids[:5]:
            print(f"  {k}: {by_oid[k]}")

    # Check city values
    print(f"City counts: {dict(Counter(r['city'] for r in rows).most_common())}")
    # Check status values
    print(f"Status counts: {dict(Counter(r['status'] for r in rows).most_common())}")
    # Check source_system values
    print(f"Source system counts: {dict(Counter(r['source_system'] for r in rows).most_common())}")
    # Check is_test values
    print(f"is_test counts: {dict(Counter(r['is_test'] for r in rows).most_common())}")
    # Check promo_code values
    print(f"promo_code counts: {dict(Counter(r['promo_code'] for r in rows).most_common())}")
    # Check promised_minutes values
    print(f"promised_minutes counts: {dict(Counter(r['promised_minutes'] for r in rows).most_common())}")
    # Check delivery_fee values
    print(f"delivery_fee counts: {dict(Counter(r['delivery_fee'] for r in rows).most_common())}")

    # Timestamp format patterns
    has_Z = sum(1 for r in rows if r["created_at"].endswith("Z"))
    has_T = sum(1 for r in rows if "T" in r["created_at"])
    has_plus = sum(1 for r in rows if "+" in r["created_at"])
    print(f"created_at: ends with Z={has_Z}, has T={has_T}, has +={has_plus}")
    # Cross-tab source_system vs Z
    ct = Counter((r["source_system"], r["created_at"].endswith("Z"), "T" in r["created_at"]) for r in rows)
    print(f"source_system x endsZ x hasT: {dict(ct)}")

    # Check test orders by customer_id, order_id, etc.
    test_rows = [r for r in rows if r["is_test"] == "True"]
    print(f"Sample is_test==True rows ({len(test_rows)}):")
    for r in test_rows[:5]:
        print(" ", r)
    non_test_suspicious = [
        r for r in rows
        if r["is_test"] != "True" and (
            "TEST" in r["order_id"].upper() or
            "TEST" in r["customer_id"].upper() or
            "TEST" in r["store_id"].upper() or
            "TEST" in r["rider_id"].upper() or
            float(r["gmv"]) == 0 or
            float(r["gmv"]) > 10000
        )
    ]
    print(f"Non-is_test suspicious rows: {len(non_test_suspicious)}")
    for r in non_test_suspicious[:10]:
        print(" ", r)

    # Check REFUNDED rows and negative GMV
    refund_rows = [r for r in rows if r["status"] == "REFUNDED"]
    neg_gmv_rows = [r for r in rows if float(r["gmv"]) < 0]
    print(f"REFUNDED rows: {len(refund_rows)}, negative GMV rows: {len(neg_gmv_rows)}")
    print(f"REFUNDED with positive GMV: {sum(1 for r in refund_rows if float(r['gmv']) >= 0)}")
    print(f"Non-REFUNDED with negative GMV: {sum(1 for r in neg_gmv_rows if r['status'] != 'REFUNDED')}")
    print(f"Sample REFUNDED rows:")
    for r in refund_rows[:5]:
        print(" ", r)
    # Check how refund order_ids link to parent order_ids
    ref_suffix = Counter(r["order_id"][-2:] if "-" in r["order_id"] else "NO_DASH" for r in refund_rows)
    print(f"Refund order_id suffixes: {dict(ref_suffix)}")
    non_dash_ref = [r["order_id"] for r in refund_rows if "-" not in r["order_id"]]
    print(f"Refund order_ids without dash: {len(non_dash_ref)}, sample: {non_dash_ref[:5]}")
    base_oids = set(r["order_id"] for r in rows if r["status"] == "DELIVERED")
    ref_matched = sum(1 for r in refund_rows if r["order_id"].replace("-R", "") in base_oids)
    print(f"Refund rows matching a DELIVERED order_id via strip '-R': {ref_matched} / {len(refund_rows)}")
    ref_unmatched = [r for r in refund_rows if r["order_id"].replace("-R", "") not in base_oids]
    print(f"Unmatched refund rows: {len(ref_unmatched)}, sample: {ref_unmatched[:5]}")

    # Check refund row duplicate order_ids
    ref_oid_counts = Counter(r["order_id"] for r in refund_rows)
    print(f"Duplicate refund order_ids: {sum(1 for v in ref_oid_counts.values() if v > 1)}")

    # Check other statuses
    for st in set(r["status"] for r in rows):
        if st not in ("DELIVERED", "REFUNDED"):
            sample = [r for r in rows if r["status"] == st][:3]
            print(f"Status {st} sample: {sample}")

    # Check negative discount, delivery_fee, delivered_minutes
    neg_disc = sum(1 for r in rows if float(r["discount"]) < 0)
    neg_fee = sum(1 for r in rows if float(r["delivery_fee"]) < 0)
    neg_min = sum(1 for r in rows if r["delivered_minutes"] != "" and float(r["delivered_minutes"]) < 0)
    high_min = sum(1 for r in rows if r["delivered_minutes"] != "" and float(r["delivered_minutes"]) > 60)
    zero_min = sum(1 for r in rows if r["delivered_minutes"] != "" and float(r["delivered_minutes"]) == 0)
    print(f"neg_disc={neg_disc}, neg_fee={neg_fee}, neg_min={neg_min}, zero_min={zero_min}, high_min(>60)={high_min}")

    # Check customers, stores, riders, experiment_assignment
    with open(RAW / "customers.csv", newline="", encoding="utf-8") as f:
        custs = list(csv.DictReader(f))
    print(f"\n=== CUSTOMERS.CSV === rows={len(custs)}, unique={len(set(r['customer_id'] for r in custs))}")
    print(f"Customer cities: {dict(Counter(r['city'] for r in custs))}")
    cust_ids = set(r["customer_id"] for r in custs)
    orphan_cust = [r["customer_id"] for r in rows if r["customer_id"] not in cust_ids]
    print(f"Order rows with customer_id not in customers.csv: {len(orphan_cust)}, unique: {len(set(orphan_cust))}, sample: {sorted(set(orphan_cust))[:10]}")

    with open(RAW / "stores.csv", newline="", encoding="utf-8") as f:
        stores = list(csv.DictReader(f))
    store_map = {r["store_id"]: r for r in stores}
    print(f"\n=== STORES.CSV === rows={len(stores)}")
    orphan_store = [r["store_id"] for r in rows if r["store_id"] not in store_map]
    print(f"Order rows with store_id not in stores.csv: {len(orphan_store)}, sample: {sorted(set(orphan_store))[:10]}")

    with open(RAW / "riders.csv", newline="", encoding="utf-8") as f:
        riders = list(csv.DictReader(f))
    rider_map = {r["rider_id"]: r for r in riders}
    print(f"\n=== RIDERS.CSV === rows={len(riders)}")
    orphan_rider = [r["rider_id"] for r in rows if r["rider_id"] not in rider_map]
    print(f"Order rows with rider_id not in riders.csv: {len(orphan_rider)}, sample: {sorted(set(orphan_rider))[:10]}")

    with open(RAW / "experiment_assignment.csv", newline="", encoding="utf-8") as f:
        exp = list(csv.DictReader(f))
    print(f"\n=== EXPERIMENT_ASSIGNMENT.CSV === rows={len(exp)}, unique={len(set(r['customer_id'] for r in exp))}")
    print(f"Groups: {dict(Counter(r['experiment_group'] for r in exp))}")
    print(f"assigned_at: {dict(Counter(r['assigned_at'] for r in exp))}")
    exp_ids = set(r["customer_id"] for r in exp)
    print(f"Customers in customers.csv not in exp: {len(cust_ids - exp_ids)}")
    print(f"Customers in exp not in customers.csv: {len(exp_ids - cust_ids)}")

    # Check city mismatches between order city (cleaned) and store city
    city_norm_map = {
        "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
        "mumbai": "Mumbai", "bombay": "Mumbai", "mum": "Mumbai",
        "gurugram": "Gurugram", "gurgaon": "Gurugram", "ggn": "Gurugram",
        "hyderabad": "Hyderabad", "hyd": "Hyderabad", "secunderabad": "Hyderabad"
    }
    mismatch = 0
    unmapped = Counter()
    for r in rows:
        key = r["city"].strip().lower()
        norm = city_norm_map.get(key)
        if not norm:
            unmapped[r["city"]] += 1
        elif r["store_id"] in store_map and norm != store_map[r["store_id"]]["city"]:
            mismatch += 1
    print(f"\nUnmapped cities: {dict(unmapped)}, city vs store city mismatch: {mismatch}")

    # Check if customer city differs from store city
    cust_map = {r["customer_id"]: r["city"] for r in custs}
    cc_mismatch = sum(1 for r in rows if r["customer_id"] in cust_map and r["store_id"] in store_map and cust_map[r["customer_id"]] != store_map[r["store_id"]]["city"])
    print(f"Customer city vs store city mismatch (raw rows): {cc_mismatch}")

    # Check duplicate composition by status, is_test, source_system
    dup_rows_extra = Counter()
    seen = set()
    for r in rows:
        t = tuple(r[c] for c in cols)
        if t in seen:
            dup_rows_extra[(r["status"], r["is_test"], r["source_system"])] += 1
        else:
            seen.add(t)
    print(f"\nExact duplicate extra rows by (status, is_test, source_system): {dict(dup_rows_extra)}")

    # Check order_id dup composition (by order_id)
    oid_extra = Counter()
    seen_oid = set()
    for r in rows:
        if r["order_id"] in seen_oid:
            oid_extra[(r["status"], r["is_test"], r["source_system"])] += 1
        else:
            seen_oid.add(r["order_id"])
    print(f"order_id duplicate extra rows by (status, is_test, source_system): {dict(oid_extra)}")

    # Check timestamp range in IST
    def parse_ist(r):
        s = r["created_at"]
        if r["source_system"] == "legacy_pos" or s.endswith("Z"):
            dt = datetime.strptime(s.replace("Z", ""), "%Y-%m-%dT%H:%M:%S")
            return dt + timedelta(hours=5, minutes=30)
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")

    dts = [parse_ist(r) for r in rows]
    print(f"\nTimestamp IST range: min={min(dts)}, max={max(dts)}")
    launch_dt = datetime(2026, 9, 28, 0, 0, 0)
    pre_night = sum(1 for r, dt in zip(rows, dts) if dt < launch_dt and dt.hour < 4)
    post_night = sum(1 for r, dt in zip(rows, dts) if dt >= launch_dt and dt.hour < 4)
    print(f"Raw rows hour<4 IST: pre-launch={pre_night}, post-launch={post_night}")

if __name__ == "__main__":
    profile()
