"""Jalankan python evaluasi.py untuk memperbarui tiga tabel evaluasi dari data lokal."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from banding_klaster import compare_clusters
import engine as dm

ROOT = Path(__file__).resolve().parent
METHODS = ("awal", "wilson", "konsisten")


def summarize_groups(pairs, period, variant):
    for segment, rules in pairs.items():
        for method in METHODS:
            selected = rules if method == "awal" else rules.loc[rules[method]]
            yield dict(periode=period, fitur=variant, kelompok=segment, metode=method,
                       awal=len(rules), dipilih=len(selected), bertahan=int(selected.lolos.sum()),
                       cakupan=len(selected)/len(rules) if len(rules) else np.nan,
                       proporsi=selected.lolos.mean(), produk=selected.A.nunique())


def train_only(weekly, products):
    """Semua perbandingan kandidat berhenti pada akhir 2025."""
    mask = weekly.index.get_level_values(dm.WEEK) < pd.Timestamp("2026-01-01")
    w = weekly.loc[mask, ["volume", "log_volume", "hari"]].copy()
    w["log_harian"] = np.log1p(w.volume / w.hari)
    p = products.loc[w.index]
    periods = w.index.get_level_values(dm.WEEK).to_period("Q")
    rows = []
    with threadpool_limits(limits=1):
        for q in pd.period_range("2025Q1", "2025Q4", freq="Q"):
            for variant, col in [("Mingguan", "log_volume"), ("Harian", "log_harian")]:
                train, valid = w.loc[periods < q].copy(), w.loc[periods == q].copy()
                cols = [col, "hari"]
                scaler = StandardScaler().fit(train[cols])
                km = dm.kmeans(scaler.transform(train[cols]), 2)
                names = dm.segment_names(train, km)
                train["segmen"] = [names[i] for i in km.labels_]
                valid["segmen"] = [names[i] for i in km.predict(scaler.transform(valid[cols]))]
                pairs = dm.evaluate_rules(p, train, valid)
                rows.extend(summarize_groups(pairs, str(q), variant))
    return pd.DataFrame(rows)


def check_2026(analysis):
    """Ukur aturan yang sama per triwulan. Tidak ada pemilihan ulang atau pelatihan."""
    rows = list(summarize_groups(analysis.pairs, "2026", "Mingguan"))
    test = analysis.weekly.loc[analysis.weekly.masa.eq("Uji")]
    periods = test.index.get_level_values(dm.WEEK).to_period("Q")
    with threadpool_limits(limits=1):
        for q in sorted(periods.unique()):
            window = test.loc[periods == q]
            report = {}
            for seg, frame in analysis.pairs.items():
                group = window if seg == "Global" else window.loc[window.segmen == seg]
                x = analysis.products.loc[group.index]
                a, b = x.columns.get_indexer(frame.A), x.columns.get_indexer(frame.B)
                metrics = dm.summarize(dm.cooccurrence(x), a, b, len(group))
                # Jika produk tidak muncul, confidence tidak terdefinisi dan aturan gagal.
                report[seg] = frame.assign(lolos=dm.passes(metrics).to_numpy())
            rows.extend(summarize_groups(report, str(q), "Mingguan"))
    return pd.DataFrame(rows)


def main():
    dataset = ROOT / "Dataset" / "volume_usda.csv.gz"
    weekly, products, _ = dm.prepare(dataset)
    clusters = compare_clusters(weekly)
    validation = train_only(weekly, products)
    tested = check_2026(dm.build(dataset))
    out = ROOT / "hasil"
    out.mkdir(exist_ok=True)
    for name, frame in (("klaster_2025", clusters), ("validasi_2025", validation),
                        ("uji_2026", tested)):
        frame.to_csv(out / f"{name}.csv", index=False, float_format="%.10f", lineterminator="\n")
    print("Validasi 2025 per kelompok dan metode")
    print(validation.groupby(["fitur", "kelompok", "metode"])[["cakupan", "proporsi"]].mean().round(4))
    print("Periode uji 2026 dengan daftar tetap")
    print(tested.loc[tested.metode.eq("konsisten")].to_string(index=False))


if __name__ == "__main__":
    main()
