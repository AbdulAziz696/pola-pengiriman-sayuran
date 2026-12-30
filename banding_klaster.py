"""Bandingkan dua kelompok aktivitas tanpa memakai periode uji akhir."""
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits


def compare_clusters(weekly: pd.DataFrame) -> pd.DataFrame:
    """Latih sampai akhir triwulan sebelumnya, lalu nilai pada triwulan berikutnya."""
    batas = pd.Timestamp("2026-01-01")
    tanggal = weekly.index.get_level_values("tuesday_week_ending")
    profil = weekly.loc[tanggal < batas, ["log_volume", "hari", "volume"]].sort_index()
    periode = profil.index.get_level_values("tuesday_week_ending").to_period("Q")
    dasar = profil[["log_volume", "hari"]].to_numpy()
    # Varian intensitas mengganti total pekanan dengan rata-rata per hari aktif.
    intensitas = np.column_stack((np.log1p(profil.volume / profil.hari), profil.hari))
    hasil = []

    def sil(x, label):
        return float(silhouette_score(x, label, sample_size=min(2000, len(x)), random_state=42))

    with threadpool_limits(limits=1):
        for q in pd.period_range("2025Q1", "2025Q4", freq="Q"):
            latih, valid = periode < q, periode == q
            if min(latih.sum(), valid.sum()) < 3:
                raise ValueError(f"Data latih atau validasi untuk {q} belum lengkap.")
            # Semua skor diukur pada skala fitur dasar agar dapat dibandingkan.
            skala = StandardScaler().fit(dasar[latih])
            x, z = skala.transform(dasar[latih]), skala.transform(dasar[valid])
            skala_i = StandardScaler().fit(intensitas[latih])
            xi, zi = skala_i.transform(intensitas[latih]), skala_i.transform(intensitas[valid])
            km = KMeans(n_clusters=2, random_state=42, n_init=20, max_iter=300).fit(x)
            harian = KMeans(n_clusters=2, random_state=42, n_init=20, max_iter=300).fit(xi)
            gmm = GaussianMixture(n_components=2, covariance_type="full", reg_covar=1e-5,
                                  random_state=42, n_init=5, max_iter=300).fit(x)
            if not gmm.converged_:
                raise RuntimeError(f"Gaussian Mixture belum konvergen untuk {q}.")
            # Ward tidak memiliki predict. Dekati label baru dengan pusat latih terdekat.
            ward = AgglomerativeClustering(n_clusters=2, linkage="ward").fit_predict(x)
            pusat = np.array([x[ward == i].mean(axis=0) for i in (0, 1)])
            proyeksi = np.sum((z[:, None] - pusat) ** 2, axis=2).argmin(axis=1)
            for nama, y, pred in [
                ("K-Means", km.labels_, km.predict(z)),
                ("K-Means harian", harian.labels_, harian.predict(zi)),
                ("Gaussian Mixture", gmm.predict(x), gmm.predict(z)),
                ("Ward", ward, proyeksi),
            ]:
                p = np.bincount(pred, minlength=2).min() / len(pred)
                hasil.append(dict(triwulan=f"T{q.quarter}", model=nama,
                                  silhouette_latih=sil(x, y),
                                  silhouette=sil(z, pred) if p else np.nan,
                                  dbi=float(davies_bouldin_score(z, pred)) if p else np.nan,
                                  proporsi_min=float(p)))
    return pd.DataFrame(hasil)
