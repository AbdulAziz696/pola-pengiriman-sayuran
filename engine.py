"""Analisis distrik–pekan dengan konfigurasi yang sama seperti notebook proyek 02."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from prioritas import tag_rules

WEEK = "tuesday_week_ending"
KEY = ["district", WEEK]
FEATURES = ["log_volume", "hari"]
SEGMENTS = ("Padat", "Ringan", "Global")
TONS = 4.5359237  # 1 tenkunits = 10.000 pon
SUP, CONF, LIFT = .02, .70, 1.20
SEED = 42


def prepare(path: Path):
    raw = pd.read_csv(path, low_memory=False)
    # Cek duplikasi di seluruh 14 kolom sebelum memilih atribut model.
    data = raw.drop_duplicates()[KEY + ["date", "commodity", "tenkunits"]].copy()
    for col in ("date", WEEK):
        data[col] = pd.to_datetime(data[col], errors="coerce")
    for col in ("district", "commodity"):
        data[col] = data[col].astype("string").str.strip().replace("", pd.NA)
    data["tenkunits"] = pd.to_numeric(data.tenkunits, errors="coerce")
    data = data.dropna()
    data = data.loc[np.isfinite(data.tenkunits) & data.tenkunits.gt(0)]
    if not ((data[WEEK] - data.date).dt.days.between(0, 6) & data[WEEK].dt.day_of_week.eq(1)).all():
        raise ValueError("Periksa kesesuaian tanggal laporan dengan akhir pekan USDA.")
    weekly = data.groupby(KEY).agg(volume=("tenkunits", "sum"), hari=("date", "nunique"),
                                    jenis=("commodity", "nunique"))
    weekly["log_volume"] = np.log1p(weekly.volume)
    presence = data.groupby(KEY + ["commodity"]).size().unstack(fill_value=0).gt(0)
    if not weekly.index.equals(presence.index):
        raise ValueError("Urutan distrik dan pekan berbeda pada kedua matriks.")
    return weekly, presence, (len(raw), len(data))


def scores(x, y):
    return dict(silhouette=silhouette_score(x, y, sample_size=min(2000, len(x)), random_state=SEED),
                dbi=davies_bouldin_score(x, y))


def kmeans(x, k, seed=SEED):
    return KMeans(n_clusters=k, n_init=20, max_iter=300, random_state=seed).fit(x)


def segment_names(train, model):
    order = train.groupby(model.labels_).volume.median().sort_values().index
    return dict(zip(order, ["Ringan", "Padat"], strict=True))


def cooccurrence(baskets):
    # Float64 mempercepat perkalian. Semua jumlah di sini bilangan bulat kecil.
    x = baskets.to_numpy(dtype=np.float64)
    return (x.T @ x).astype(np.int64)


def summarize(counts, i, j, n):
    na, nb, ab = counts[i, i], counts[j, j], counts[i, j]
    with np.errstate(divide="ignore", invalid="ignore"):
        return pd.DataFrame(dict(n=n, nA=na, nB=nb, nAB=ab, support=ab/n,
                                 confidence=ab/na, lift=(ab*n)/(na*nb),
                                 leverage=(ab*n-na*nb)/(n*n)))


def passes(table):
    return (table.support.ge(SUP) & table.confidence.ge(CONF) & table.lift.ge(LIFT))


def rules(train, test):
    """Apriori hingga dua item. Tetapkan urutan hanya dari periode latih."""
    cols = train.columns[train.mean().ge(SUP)]
    counts = cooccurrence(train[cols])
    i, j = np.where(counts >= np.ceil(SUP * len(train)))
    names = cols.str.split(",").str[0].to_numpy()
    keep = (i != j) & (names[i] != names[j])
    i, j = i[keep], j[keep]
    base = summarize(counts, i, j, len(train))
    base["A"], base["B"] = cols[i], cols[j]
    frozen = base.loc[passes(base)].sort_values(
        ["leverage", "confidence", "A", "B"], ascending=[False, False, True, True])
    # Bekukan penanda prioritas tanpa melihat satu pun nilai uji.
    frozen = tag_rules(frozen, train)
    # Periode berikut hanya digunakan untuk mengukur ulang aturan yang dibekukan.
    ev = summarize(cooccurrence(test[cols]), i[frozen.index], j[frozen.index], len(test))
    out = pd.concat([frozen.reset_index(drop=True), ev.add_suffix("_uji")], axis=1)
    out["lolos"] = passes(ev)
    return out


@dataclass(frozen=True)
class Analysis:
    weekly: pd.DataFrame
    products: pd.DataFrame
    records: tuple[int, int]
    scaler: StandardScaler
    model: KMeans
    names: dict
    tuning: pd.DataFrame
    test: dict
    pairs: dict[str, pd.DataFrame]

    def predict(self, volume: float, days: int) -> str:
        if not np.isfinite(volume) or volume <= 0 or not 1 <= days <= 7 or int(days) != days:
            raise ValueError("Isi volume positif dan pilih 1 sampai 7 hari aktif.")
        x = self.scaler.transform(pd.DataFrame([[np.log1p(volume), days]], columns=FEATURES))
        return self.names[self.model.predict(x)[0]]

    def candidates(self, segment: str, product: str) -> pd.DataFrame:
        """Urutan utama memakai konsistensi historis, kemudian leverage latih."""
        pool = self.pairs[segment]
        return pool.loc[pool.A.eq(product)].sort_values(
            "konsisten", ascending=False, kind="stable")

    def compare(self, a: str, b: str):
        """Bandingkan juga saat pasangan tidak lulus ambang di segmen lain."""
        data = self.weekly[["segmen", "masa"]].copy()
        data["A"], data["B"] = self.products[a], self.products[b]
        data["AB"] = data.A & data.B
        rows = []
        for seg in SEGMENTS:
            df = data if seg == "Global" else data.loc[data.segmen == seg]
            for period, group in df.groupby("masa"):
                na, nb, both = (int(group[c].sum()) for c in ("A", "B", "AB"))
                rows.append(dict(segmen=seg, masa=period, n=len(group), nA=na, nAB=both,
                                 support=both/len(group), confidence=both/na if na else np.nan,
                                 lift=both*len(group)/(na*nb) if na*nb else np.nan))
        return pd.DataFrame(rows)


def evaluate_rules(products, train, test):
    # Kolom dari masa depan tidak boleh memengaruhi pencarian kandidat.
    known = products.loc[train.index].any()
    baskets = products.loc[:, known]
    result = {}
    for seg in SEGMENTS:
        left = train if seg == "Global" else train.loc[train.segmen == seg]
        right = test if seg == "Global" else test.loc[test.segmen == seg]
        result[seg] = rules(baskets.loc[left.index], baskets.loc[right.index])
    return result


def build(path: Path) -> Analysis:
    weekly, products, records = prepare(path)
    mask = weekly.index.get_level_values(WEEK) < pd.Timestamp("2026-01-01")
    train, test = weekly.loc[mask].copy(), weekly.loc[~mask].copy()
    scaler = StandardScaler().fit(train[FEATURES])
    x, z = scaler.transform(train[FEATURES]), scaler.transform(test[FEATURES])
    with threadpool_limits(limits=1):
        candidates = {k: kmeans(x, k) for k in range(2, 6)}
        tuning = pd.DataFrame([dict(k=k, **scores(x, m.labels_)) for k, m in candidates.items()])
        best = int(tuning.sort_values(["silhouette", "dbi"], ascending=[False, True]).k.iloc[0])
        if best != 2:
            raise ValueError("Data ini tidak sesuai dengan model dua segmen di notebook. Periksa salinan USDA.")
        model = candidates[best]
        names = segment_names(train, model)
        labels = model.predict(z)
        train["segmen"] = [names[i] for i in model.labels_]
        test["segmen"] = [names[i] for i in labels]
        train["masa"], test["masa"] = "Latih", "Uji"
        results = scores(z, labels)
        pairs = evaluate_rules(products, train, test)
    joined = pd.concat([train, test]).sort_index()
    return Analysis(joined, products, records, scaler, model, names, tuning, results, pairs)


def validate(analysis: Analysis):
    """Latih ulang dengan jendela waktu yang bertambah setiap triwulan."""
    data = analysis.weekly.loc[analysis.weekly.masa == "Latih"]
    quarters = data.index.get_level_values(WEEK).to_period("Q")
    rows = []
    with threadpool_limits(limits=1):
        x = analysis.scaler.transform(data[FEATURES])
        ari = [adjusted_rand_score(analysis.model.labels_, kmeans(x, 2, s).labels_)
               for s in [7, 21, 42, 84, 123]]
        for q in pd.period_range("2025Q1", "2025Q4", freq="Q"):
            train, test = data.loc[quarters < q].copy(), data.loc[quarters == q].copy()
            scaler = StandardScaler().fit(train[FEATURES])
            x, z = scaler.transform(train[FEATURES]), scaler.transform(test[FEATURES])
            for k in range(2, 6):
                model = kmeans(x, k)
                labels = model.predict(z)
                row = dict(triwulan=f"T{q.quarter}", k=k, **scores(z, labels))
                if k == 2:
                    names = segment_names(train, model)
                    train["segmen"] = [names[i] for i in model.labels_]
                    test["segmen"] = [names[i] for i in labels]
                    for seg, frame in evaluate_rules(analysis.products, train, test).items():
                        row[seg] = float(frame.lolos.mean())
                        row[f"{seg}_n"] = len(frame)
                        row[f"{seg}_bertahan"] = int(frame.lolos.sum())
                        for method in ("wilson", "konsisten"):
                            selected = frame.loc[frame[method]]
                            prefix = f"{seg}_{method}"
                            row[prefix] = float(selected.lolos.mean())
                            row[f"{prefix}_n"] = len(selected)
                            row[f"{prefix}_bertahan"] = int(selected.lolos.sum())
                rows.append(row)
    return pd.DataFrame(rows), min(ari)
