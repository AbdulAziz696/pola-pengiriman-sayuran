"""Seleksi aturan memakai laporan latih saja. Parameter ditetapkan sebelum evaluasi."""
import numpy as np
import pandas as pd


def wilson_lower(hits, total):
    """Batas bawah Wilson satu sisi 95%. Dipakai sebagai penyangga, bukan jaminan."""
    z = 1.6448536269514722
    n = np.asarray(total, dtype=float)
    k = np.asarray(hits, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = k / n
        low = (p + z*z/(2*n) - z*np.sqrt((p*(1-p) + z*z/(4*n))/n)) / (1 + z*z/n)
    return np.where(n > 0, np.maximum(0, low), 0.0)


def tag_rules(rules, train):
    """Beri dua label kandidat sebelum mengakses periode berikutnya.

    train adalah matriks biner satu segmen, diindeks distrik dan akhir pekan.
    Urutan aturan dan batas dasar Apriori dipertahankan.
    """
    out = rules.copy()
    out["bawah_support"] = wilson_lower(out.nAB, len(train))
    out["bawah_confidence"] = wilson_lower(out.nAB, out.nA)
    out["wilson"] = (out.bawah_support.ge(.02) & out.bawah_confidence.ge(.70)
                     & out.lift.ge(1.20))
    periods = train.index.get_level_values("tuesday_week_ending").to_period("Q")
    # Semua aturan dinilai di dalam segmen yang sama dengan model latih saat itu.
    cols = pd.Index(pd.concat([out.A, out.B]).unique())
    i, j = cols.get_indexer(out.A), cols.get_indexer(out.B)
    x = train.loc[:, cols].to_numpy(dtype=np.float64)
    counts = np.zeros(len(out), dtype=int)
    if len(train):
        for q in pd.period_range(end=periods.max(), periods=4, freq="Q"):
            sample = x[periods == q]
            n = len(sample)
            if n == 0:
                continue
            c = (sample.T @ sample).astype(np.int64)
            ab, a, b = c[i, j], c[i, i], c[j, j]
            # Batas 2%, 70%, 1,20. Syarat pertama mengharuskan keduanya hadir.
            counts += ((50*ab >= n) & (10*ab >= 7*a) & (5*ab*n >= 6*a*b))
    out["triwulan_lolos"] = counts
    out["konsisten"] = counts >= 3
    return out
