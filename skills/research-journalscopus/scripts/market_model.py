#!/usr/bin/env python3
"""Two-way market sizing (demand and supply), three scenarios, with a regional split.

Demand side:  population x target-age share x need x ability to pay  -> addressable people
Supply side:  specialists x cases/yr + general practitioners x share doing it x cases/yr -> new cases/yr
Value:        new cases x product mix x price per case (incl. follow-up visits)
Check:        new cases / addressable should be a few % per year; far outside that, an input is off.

Regions: weight = population x min(GRDP per capita / national, cap). Supply density =
specialists per 1 million people. White space = demand share above the mean AND density
below the national figure.

Usage:  python3 market_model.py ASSUMPTIONS.json DATA_DIR OUT_DIR
  ASSUMPTIONS.json  see assumptions_orthodontics.json beside this script (every input carries its source)
  DATA_DIR          holds provinces.json (provinces.py) and, for the regional split, pdgi_by_region.json (pdgi_counts.py)
Writes: OUT_DIR/model_national.json, OUT_DIR/model_regions.json, and prints both tables.
"""
import json, os, sys

SCEN = ("low", "base", "high")


def val(x, k):
    """An input is either one number for all scenarios or {low, base, high}."""
    return x[k] if isinstance(x, dict) else x


def num(entry, k):
    return val(entry["value"], k)


def national(A):
    out = {}
    for k in SCEN:
        pop = num(A["population"], k)
        pool = pop * num(A["target_age_share"], k)
        addressable = pool * num(A["need_share"], k) * num(A["ability_to_pay_share"], k)
        spec = num(A["specialists"], k) * num(A["cases_per_specialist"], k)
        gp = num(A["general_practitioners"], k) * num(A["gp_share_doing_it"], k) * num(A["cases_per_gp"], k)
        starts = spec + gp
        mix = {p: val(v["share"], k) for p, v in A["products"].items()}
        price = {p: val(v["price_jt"], k) for p, v in A["products"].items()}
        if abs(sum(mix.values()) - 1) > 0.001:
            sys.exit(f"product shares for scenario {k} sum to {sum(mix.values()):.3f}, not 1")
        rev_by = {p: starts * mix[p] * price[p] / 1e6 for p in mix}  # Rp trillion
        rev = sum(rev_by.values())
        out[k] = {"pool": pool, "addressable": addressable, "starts_specialist": spec, "starts_gp": gp, "starts": starts,
                  "penetration": starts / addressable, "ticket_jt": sum(mix[p] * price[p] for p in mix),
                  "revenue_T": rev, "revenue_usd_m": rev * 1e6 / num(A["idr_per_usd"], k),
                  "patients_by_product": {p: starts * mix[p] for p in mix}, "revenue_by_product_T": rev_by,
                  "active_users": starts * A.get("treatment_years", {"value": 1.75})["value"]}
    return out


def regions(A, nat, data_dir):
    prov = {p["code"]: p for p in json.load(open(os.path.join(data_dir, "provinces.json")))}
    sup_path = os.path.join(data_dir, "pdgi_by_region.json")
    if not os.path.exists(sup_path):
        return None
    sup = json.load(open(sup_path))
    nat_grdp, cap = A["national_grdp_pc_k"]["value"], A.get("income_cap", {"value": 2.0})["value"]
    rows = []
    for s in sup:
        pop = sum(prov[c]["pop2025"] for c in s["bps_codes"])
        grdp = sum(prov[c]["pop2025"] * prov[c]["grdp_pc_k"] for c in s["bps_codes"]) / pop
        rows.append({"region": s["region"], "pop": pop, "grdp_pc_k": round(grdp), "spec": s["spec"], "drg": s["drg"],
                     "income_idx": min(grdp / nat_grdp, cap)})
    tw = sum(r["pop"] * r["income_idx"] for r in rows)
    ts = sum(r["spec"] for r in rows)
    tp = sum(r["pop"] for r in rows)
    density_nat = ts / tp * 1e6
    for r in rows:
        r["demand_share"] = r["pop"] * r["income_idx"] / tw
        r["spec_per_m"] = r["spec"] / r["pop"] * 1e6
        r["drg_per_100k"] = r["drg"] / r["pop"] * 1e5
        for k in SCEN:
            r[f"revenue_{k}_bn"] = nat[k]["revenue_T"] * 1000 * r["demand_share"]
            r[f"starts_{k}"] = nat[k]["starts"] * r["demand_share"]
        r["white_space"] = r["demand_share"] > 1 / len(rows) and r["spec_per_m"] < density_nat
    rows.sort(key=lambda r: -r["revenue_base_bn"])
    return {"density_national_per_m": density_nat, "specialists_in_branches": ts, "rows": rows}


def main(assumptions, data_dir, out_dir):
    A = json.load(open(assumptions))
    nat = national(A)
    os.makedirs(out_dir, exist_ok=True)
    json.dump(nat, open(os.path.join(out_dir, "model_national.json"), "w"), indent=1)
    for k, r in nat.items():
        print(f"{k:5} addressable {r['addressable'] / 1e6:6.2f} M | new cases {r['starts'] / 1e3:6.0f} k "
              f"(specialist {r['starts_specialist'] / 1e3:.0f}k + GP {r['starts_gp'] / 1e3:.0f}k) | {r['penetration'] * 100:4.1f}%/yr | "
              f"ticket Rp {r['ticket_jt']:.1f} jt | Rp {r['revenue_T']:.2f} T (US$ {r['revenue_usd_m']:.0f} M)")
    reg = regions(A, nat, data_dir)
    if reg:
        json.dump(reg, open(os.path.join(out_dir, "model_regions.json"), "w"), indent=1)
        print(f"\nnational density {reg['density_national_per_m']:.2f} per 1 M (specialists in branches: {reg['specialists_in_branches']})")
        print(f"{'region':26}{'pop M':>7}{'spec':>6}{'/1M':>6}{'dem%':>6}{'Rp bn':>8}  white space")
        for r in reg["rows"]:
            print(f"{r['region']:26}{r['pop'] / 1e6:7.2f}{r['spec']:6}{r['spec_per_m']:6.1f}{r['demand_share'] * 100:6.1f}{r['revenue_base_bn']:8.0f}  {'yes' if r['white_space'] else ''}")
    else:
        print("\n(no pdgi_by_region.json in DATA_DIR: regional split skipped)")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
