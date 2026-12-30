"""Dashboard lokal proyek 02. Jalankan dari folder ini dengan Streamlit."""
from pathlib import Path
from typing import cast

import altair as alt
import pandas as pd
import streamlit as st

import engine as dm
import prioritas

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "Dataset" / "volume_usda.csv.gz"
if not DATA.is_file():
    DATA = ROOT / "volume_usda.csv.gz"
SOURCE = "https://agtransport.usda.gov/Truck/Refrigerated-Truck-Volumes/rfpn-7etz"
GREEN, AMBER, BLUE = "#087358", "#BF6A1A", "#3D7698"
LABELS = {
    "Cauliflower": "Kembang kol", "Broccoli": "Brokoli", "Cabbage": "Kubis",
    "Cucumbers": "Mentimun", "Tomatoes": "Tomat", "Tomatoes, Cherry": "Tomat ceri",
    "Carrots": "Wortel", "Celery": "Seledri", "Lettuce, Romaine": "Selada romaine",
    "Lettuce, Iceberg": "Selada iceberg", "Lettuce, Other": "Selada lainnya",
    "Lettuce, Green Leaf": "Selada hijau", "Lettuce, Red Leaf": "Selada merah",
    "Spinach": "Bayam", "Potatoes": "Kentang", "Sweet Potatoes": "Ubi jalar",
    "Tomatoes, Grape Type": "Tomat anggur", "Peppers, Bell Type": "Paprika",
    "Peppers, Jalapeno": "Cabai jalapeño", "Onions, Green": "Daun bawang",
    "Onions, Dry": "Bawang bombai kering", "Garlic": "Bawang putih", "Leeks": "Bawang prei",
    "Squash, Zucchini": "Zukini", "Asparagus": "Asparagus", "Beans, Green": "Buncis",
    "Chayote": "Labu siam", "Corn, Sweet": "Jagung manis", "Daikon": "Lobak putih",
    "Eggplant": "Terung", "Parsley": "Peterseli", "Cilantro": "Daun ketumbar",
    "Chinese Cabbage": "Sawi putih", "Bok Choy": "Pakcoy", "Greens, Kale": "Kale",
    "Ginger Root": "Jahe", "Apples": "Apel", "Avocados": "Alpukat", "Papaya": "Pepaya",
    "Bananas": "Pisang", "Grapes": "Anggur", "Oranges": "Jeruk", "Peaches": "Persik",
    "Pears": "Pir", "Limes": "Jeruk nipis", "Strawberries": "Stroberi",
    "Mangoes": "Mangga", "Pineapples": "Nanas", "Watermelons": "Semangka",
    "Lemons": "Lemon", "Dragon Fruit (pitaya)": "Buah naga", "Blueberries": "Bluberi",
    "Mushrooms": "Jamur", "Pumpkins": "Labu kuning", "Long Beans": "Kacang panjang",
}
TABS = ["Simulasi", "Pasangan", "Riwayat", "Uji model"]
# Label ribuan dan desimal mengikuti format Indonesia, termasuk pada skala log.
AXIS_LABEL = ("datum.value < 1 ? replace(format(datum.value, '.4~f'), '.', ',') : "
              "replace(format(datum.value, ',.0f'), /,/g, '.')")


def short(s):
    return LABELS.get(s, s)


def full(s):
    return f"{short(s)}  ·  {s}" if s != short(s) else s


def num(x, d=0):
    if pd.isna(x):
        return "—"
    return f"{x:,.{d}f}".translate(str.maketrans(",.", ".,"))


def pct(x, d=1):
    return num(100*x, d) + "%" if pd.notna(x) else "—"


@st.cache_resource(max_entries=2, show_spinner="Menyiapkan profil mingguan dan aturan pasangan…")
def load_analysis(signature):
    # Objek yang dibagikan antarsesi hanya dibaca. Tampilan memakai salinan bila perlu.
    return dm.build(DATA)


@st.cache_data(max_entries=2, show_spinner="Menguji ulang empat triwulan 2025…")
def check_folds(signature, _analysis):
    return dm.validate(_analysis)


def download(frame, label, name):
    st.download_button(label, frame.to_csv(index=False, sep=";", decimal=",", float_format="%.8g")
                       .encode("utf-8-sig"), file_name=name + ".csv", mime="text/csv",
                       on_click="ignore", icon=":material/download:", key=f"save_{name}")


def example(dense):
    st.session_state["item"] = "Cauliflower" if dense else "Tomatoes, Cherry"
    st.session_state["volume"] = round((1100 if dense else 85) * dm.TONS, 4)
    st.session_state["days"] = 5 if dense else 1


def jump(seg, product):
    st.session_state.update(page=TABS[1], scope=None, group=seg, product=product, status="Semua", priority=False,
                            min_conf=70, min_sup=2, min_lift=1.2)


def failure(r):
    missed = []
    if r.support_uji < dm.SUP:
        missed.append("support di bawah 2%")
    if r.confidence_uji < dm.CONF:
        missed.append("confidence di bawah 70%")
    if r.lift_uji < dm.LIFT:
        missed.append("lift di bawah 1,20")
    return ", ".join(missed)


def priority_badge(r):
    label = "Prioritas" if r.konsisten else "Pantau"
    st.badge(f"{label} · {int(r.triwulan_lolos)}/4 triwulan 2025", color="blue" if r.konsisten else "orange",
             icon=":material/date_range:")


def overview(r):
    with st.grid(3, min_column_width=135):
        st.metric("Confidence", pct(r.confidence_uji, 2),
                  help="Di antara pekan dengan produk utama, berapa persen juga memuat pasangannya?")
        st.metric("Support", pct(r.support_uji, 2),
                  help="Persentase semua distrik–pekan dalam kelompok ini yang memuat kedua produk.")
        st.metric("Lift", f"{num(r.lift_uji, 2)}×",
                  help="Perbandingan frekuensi pasangan saat produk utama hadir terhadap frekuensi biasanya.")


def compare_chart(model, a, b, seg):
    table = model.compare(a, b)
    test = table.loc[table.masa.eq("Uji")].copy()
    test["label"] = test.confidence.map(lambda x: pct(x, 2))
    test["nama"] = test.segmen.replace({"Global": "Semua"})
    test["warna"] = test.segmen.map(lambda s: GREEN if s == seg else "#92B6AC")
    base = alt.Chart(test).encode(
        y=alt.Y("nama:N", title=None, sort=["Padat", "Ringan", "Semua"],
                axis=alt.Axis(labelFontSize=13, labelPadding=6, ticks=False, domain=False)),
        x=alt.X("confidence:Q", scale=alt.Scale(domain=[0, 1.28]), axis=None),
        tooltip=[alt.Tooltip("nama:N", title="Kelompok"), alt.Tooltip("nA:Q", title=short(a)),
                 alt.Tooltip("nAB:Q", title="Keduanya"), alt.Tooltip("label:N", title="Confidence")])
    bars = cast(alt.Chart, base.mark_bar(cornerRadiusEnd=5, size=17)).encode(color=alt.Color("warna:N", scale=None))
    text = cast(alt.Chart, base.mark_text(align="left", dx=5, color="#153E35", fontSize=13,
                          fontWeight=600)).encode(text="label:N")
    st.altair_chart((bars + text).properties(height=109), width="stretch",
                    alt=f"Confidence {short(a)} ke {short(b)} pada 2026 menurut kelompok.")
    return table


def simulate(model):
    if "item" not in st.session_state:
        example(True)
    entry, result = st.columns([.38, .62], gap="small")
    inputs = entry.container(border=True, gap="xsmall", height="stretch")
    with inputs:
        st.subheader("Rencana satu pekan", anchor=False)
        st.caption("Isi perkiraan untuk satu distrik asal.")
        with st.container(horizontal=True, gap="xsmall"):
            st.button("Contoh padat", on_click=example, args=(True,), key="dense")
            st.button("Contoh ringan", on_click=example, args=(False,), key="light")
        items = sorted(model.products.columns, key=short)
        item = st.selectbox("Komoditas utama", items,
                            format_func=full, key="item", persist_state="session")
        volume = st.number_input("Total semua komoditas (ton)", min_value=0.0001,
                                 step=50.0, format="%.4f", key="volume",
                                 persist_state="session", help="Ton metrik per distrik dalam satu pekan.")
        days = st.slider("Hari dengan pengiriman", 1, 7, key="days", persist_state="session")
        if volume is None or item is None or volume <= 0:
            st.info("Pilih komoditas dan isi volume positif.")
            return
        units = float(volume) / dm.TONS
        st.caption(f"Setara {num(units, 6 if units < .001 else 4).rstrip('0').rstrip(',')} unit USDA. Satu unit = 10.000 pon.")
    seg = model.predict(units, days)
    matches = model.candidates(seg, item)
    train = model.weekly.loc[model.weekly.masa == "Latih"]
    usual = train.loc[train.segmen == seg]
    nearby = [d for d in (days - 1, days + 1)
              if 1 <= d <= 7 and model.predict(units, d) != seg]
    with inputs:
        if nearby:
            st.caption(f":orange[Perlu konfirmasi] · Pada volume yang sama, "
                       f"rencana {nearby[0]} hari masuk segmen lain.")
        else:
            st.caption(f"Median segmen {seg} pada data latih adalah {num(usual.hari.median())} hari "
                       f"aktif dan {num(usual.jenis.median())} jenis komoditas.")
    with result, st.container(border=True, gap="xsmall", height="stretch"):
        with st.container(horizontal=True, gap="small", vertical_alignment="center"):
            st.badge(f"Segmen {seg}", icon=":material/local_shipping:", color="green")
            if not matches.empty:
                priority_badge(matches.iloc[0])
        extrapolation = not train.volume.min() <= units <= train.volume.max()
        if extrapolation:
            st.warning("Volume di luar rentang latih. Konfirmasikan langsung dengan pengirim.")
        if matches.empty:
            st.subheader("Belum ada pasangan yang memenuhi syarat", anchor=False)
            mask = model.weekly.segmen.eq(seg) & model.weekly.masa.eq("Latih")
            n = model.products.loc[mask, item].sum()
            st.write(f"**{short(item)}** tercatat di {num(n)} dari {num(mask.sum())} distrik–pekan "
                     f"segmen {seg} saat pelatihan. Periksa daftar kiriman aktual sebelum menyiapkan ruang.")
            st.caption("Aturan perlu support ≥ 2%, confidence ≥ 70% dan lift ≥ 1,20 saat pelatihan.")
            st.button("Lihat aturan segmen ini", on_click=jump, args=(seg, "Semua"), key="see_all")
        else:
            r = matches.iloc[0]
            st.subheader(f"{short(item)} → {short(r.B)}", anchor=False)
            st.markdown(f"Pada 2026, dari **{num(r.nA_uji)}** distrik–pekan dengan {short(item).lower()}, "
                        f"**{num(r.nAB_uji)}** juga mencatat {short(r.B).lower()}.")
            overview(r)
            # Kebijakan tindakan ditentukan dari bukti latih dan rencana, tanpa memilih ulang dari uji.
            if not r.konsisten:
                st.warning("Tunda penggunaan rutin. Pola ini belum memenuhi syarat di tiga triwulan latih.",
                           icon=":material/info:")
            elif seg == "Ringan":
                st.info("Periksa secara manual. Pola pada pekan ringan sering berubah antartriwulan.",
                        icon=":material/manage_search:")
            elif not extrapolation:
                st.success(f"Cek jadwal {short(r.B).lower()} di daftar pengiriman sebelum mengalokasikan ruang.",
                           icon=":material/task_alt:")
            if not r.lolos:
                st.caption(f":orange[Hasil uji 2026] · {failure(r)}. Pastikan isi kiriman secara langsung.")
            st.markdown("**Frekuensi pasangan saat produk utama tercatat**")
            compare_chart(model, item, r.B, seg)
            st.button(f"Lihat semua pasangan ({num(len(matches))})", on_click=jump, args=(seg, item),
                      type="primary", icon=":material/arrow_forward:", key="see_pairs")
    detail = st.expander("Posisi rencana dan cara membaca simulasi", icon=":material/scatter_plot:",
                         key="explain", on_change="rerun")
    if not detail.open:
        return
    with detail:
        points = train.sample(n=min(1600, len(train)), random_state=42).reset_index()
        points["ton"] = points.volume * dm.TONS
        plan = pd.DataFrame([dict(ton=volume, hari=days, segmen="Rencana")])
        def position(df):
            return alt.Chart(df).encode(
                x=alt.X("ton:Q", title="Volume mingguan dalam ton · skala logaritmik",

                        scale=alt.Scale(type="log"), axis=alt.Axis(labelExpr=AXIS_LABEL, tickCount=5, labelOverlap="greedy")),
                y=alt.Y("hari:Q", title="Hari aktif", scale=alt.Scale(domain=[.5, 7.5], zero=False),
                        axis=alt.Axis(values=list(range(1, 8)))),
                tooltip=[alt.Tooltip("segmen:N", title="Kelompok"), alt.Tooltip("ton:Q", title="Ton"),
                         alt.Tooltip("hari:Q", title="Hari aktif")])
        dots = cast(alt.Chart, position(points).mark_circle(size=40, opacity=.34)).encode(
            color=alt.Color("segmen:N", title=None, scale=alt.Scale(domain=["Padat", "Ringan"],
                            range=[GREEN, BLUE]), legend=alt.Legend(orient="top")))
        pin = position(plan).mark_point(filled=True, size=235, shape="diamond", color="#EA740C",
                                        stroke="#512E12", strokeWidth=1.5)
        st.markdown("**Belah ketupat jingga menunjukkan rencana Anda**")
        st.altair_chart((dots + pin).properties(height=305), width="stretch",
                        alt="Posisi volume dan hari aktif rencana di antara dua kelompok pengiriman.")
        st.caption("Titik lingkaran mewakili sampel 1.600 distrik–pekan latih. Titik yang bertumpuk "
                   "membentuk warna lebih pekat.")
        st.write("K-Means menentukan segmen dari total volume dan jumlah hari aktif. "
                 "Apriori mencari pasangan dalam setiap segmen. Prioritas berarti aturan lolos pada seluruh "
                 "data latih gabungan dan setidaknya tiga dari empat triwulan terakhir tahun 2025. "
                 "Di setiap tingkat, pasangan diurutkan menurut leverage latih. Leverage menunjukkan "
                 "selisih antara frekuensi bersama dan perkiraan jika keduanya saling bebas. "
                 "Hasil 2026 hanya untuk mengevaluasi pilihan tersebut.")
        st.write("Data historis memakai realisasi satu pekan penuh. Masukan Anda berupa perkiraan sehingga "
                 "segmen bisa berubah. Angka yang tampil adalah frekuensi historis kelompok, bukan "
                 "probabilitas untuk satu truk atau bukti bahwa kedua komoditas boleh dimuat bersama.")


def reset_filters():
    st.session_state.update(group="Padat", scope=None, product="Semua", status="Semua", priority=False, min_conf=70,
                            min_sup=2, min_lift=1.2)


def explore_pairs(model):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.subheader("Pasangan komoditas", anchor=False, width="stretch")
        st.button("Atur ulang", on_click=reset_filters, icon=":material/restart_alt:", key="clear")
    st.caption("Prioritas berarti aturan memenuhi ketiga batas pada minimal tiga dari empat triwulan 2025. "
               "Angka 2026 menunjukkan hasil pengujian terpisah.")
    with st.grid(3, min_column_width=220):
        group = st.selectbox("Kelompok", dm.SEGMENTS, key="group", persist_state="session",
                             help="Global mencakup semua distrik–pekan tanpa segmentasi.")
        rules = model.pairs[group]
        opts = ["Semua", *sorted(rules.A.unique(), key=short)]
        if st.session_state.get("product", "Semua") not in opts:
            st.session_state["product"] = "Semua"
        product = st.selectbox("Produk utama", opts, format_func=full, key="product", persist_state="session")
        status = st.selectbox("Hasil uji 2026", ["Semua", "Tetap lolos", "Perlu ditinjau"],
                              key="status", persist_state="session")
    only_priority = st.toggle("Hanya pasangan prioritas", key="priority", persist_state="session")
    with st.expander("Perketat batas pada data latih", icon=":material/tune:"):
        st.caption("Filter ini hanya menyaring hasil. Ambang pengujian tetap 2%, 70% dan 1,20.")
        with st.grid(3, min_column_width=190):
            sup = st.slider("Support minimum (%)", 2, 100, key="min_sup", persist_state="session")
            conf = st.slider("Confidence minimum (%)", 70, 100, key="min_conf", persist_state="session")
            lift = st.slider("Lift minimum", 1.2, 25.0, step=.1, key="min_lift", persist_state="session")
    filtered = rules.loc[rules.support.ge(sup/100) & rules.confidence.ge(conf/100) & rules.lift.ge(lift)]
    if only_priority:
        filtered = filtered.loc[filtered.konsisten]
    filtered = filtered.sort_values("konsisten", ascending=False, kind="stable")
    if product != "Semua":
        filtered = filtered.loc[filtered.A.eq(product)]
    if status != "Semua":
        filtered = filtered.loc[filtered.lolos.eq(status == "Tetap lolos")]
    if filtered.empty:
        st.info("Tidak ada pasangan yang sesuai. Longgarkan filter atau pilih Atur ulang.")
        return
    st.markdown(f"**{num(len(filtered))} pasangan** · {num(filtered.konsisten.sum())} prioritas · {num(filtered.lolos.sum())} lolos uji 2026")
    # Pilihan detail terpisah dari pengurutan tabel, sehingga tetap jelas di ponsel.
    names = {i: f"{short(a)} → {short(b)}" for i, a, b in zip(filtered.index, filtered.A, filtered.B)}
    choices = list(names)
    if st.session_state.get("pair") not in choices or st.session_state.get("scope") != group:
        st.session_state["pair"] = choices[0]
    st.session_state["scope"] = group
    selected = st.selectbox("Bandingkan satu pasangan", choices, format_func=names.__getitem__,
                            key="pair", persist_state="session")
    r = filtered.loc[selected]
    left, right = st.columns([.52, .48])
    with left, st.container(border=True, height="stretch"):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"**Hasil uji 2026 · {group}**")
            priority_badge(r)
        overview(r)
        if r.lolos:
            st.badge("Tetap lolos", color="green", icon=":material/check_circle:")
        else:
            st.badge("Perlu ditinjau", color="orange", icon=":material/info:")
            st.caption("Alasan peninjauan — " + failure(r) + ".")
        st.caption(f"Latih 2024–2025 · confidence {pct(r.confidence, 2)}, "
                   f"support {pct(r.support, 2)}, lift {num(r.lift, 2)}×.")
    with right, st.container(border=True, height="stretch"):
        st.markdown("**Confidence per kelompok · 2026**")
        comp = compare_chart(model, r.A, r.B, group)
        st.caption(f"{num(r.nAB_uji)} dari {num(r.nA_uji)} pengamatan dengan {short(r.A).lower()} "
                   f"juga memuat {short(r.B).lower()}.")
    with st.expander("Lihat hitungan per kelompok dan periode"):
        detail = comp.rename(columns={"segmen":"Kelompok", "masa":"Periode", "n":"Total",
                                     "nA":"Utama", "nAB":"Keduanya"})
        detail["support"] = detail.support.map(lambda x: pct(x, 2))
        detail["confidence"] = detail.confidence.map(lambda x: pct(x, 2))
        st.dataframe(detail.round(3), hide_index=True, alt="Hitungan pasangan saat latih dan uji.")
        st.caption("Total menghitung semua distrik–pekan. Tanda pisah berarti frekuensi tidak dapat dihitung.")
    st.markdown("**Daftar pasangan · hasil uji 2026**")
    table = pd.DataFrame({"Utama":filtered.A.map(short), "Pasangan":filtered.B.map(short),
                          "Triwulan 2025":filtered.triwulan_lolos.astype(str) + "/4",
                          "Bersama":filtered.nAB_uji, "Confidence":100*filtered.confidence_uji,
                          "Support":100*filtered.support_uji, "Lift":filtered.lift_uji,
                          "Status":filtered.lolos.map({True:"Tetap lolos", False:"Perlu ditinjau"})})
    st.dataframe(table, hide_index=True, height=min(355, 38 + 35*len(table)),
                 alt="Semua pasangan hasil pencarian, urut menurut prioritas dan leverage latih.",
                 column_config={c:st.column_config.NumberColumn(format="%.2f%%")
                                for c in ("Support","Confidence")} |
                               {"Lift":st.column_config.NumberColumn(format="%.2f×")})
    download(filtered.assign(kelompok=group), "Unduh hasil latih dan uji", "pasangan_" + group.lower())


def explore_history(model):
    df = model.weekly.reset_index()
    st.subheader("Riwayat pengiriman", anchor=False)
    with st.grid(3, min_column_width=210):
        year = st.selectbox("Tahun pelaporan", ["2026", "2025", "2024", "Semua"],
                            key="year", persist_state="session")
        dist = st.selectbox("Distrik asal", ["Semua", *sorted(df.district.unique())],
                            key="district", persist_state="session")
        group = st.selectbox("Segmen", ["Semua", "Padat", "Ringan"], key="hist_group",
                             persist_state="session")
    if year != "Semua":
        df = df.loc[df[dm.WEEK].dt.year.eq(int(year))]
    if dist != "Semua":
        df = df.loc[df.district.eq(dist)]
    if group != "Semua":
        df = df.loc[df.segmen.eq(group)]
    if df.empty:
        st.info("Tidak ada laporan positif untuk kombinasi ini. Coba semua tahun atau semua segmen.")
        return
    selected = df.set_index(dm.KEY)
    basket = model.products.loc[selected.index]
    totals = basket.sum().sort_values(ascending=False)
    totals = totals.loc[totals.gt(0)]
    with st.grid(4, min_column_width=148):
        st.metric("Distrik–pekan", num(len(df)), border=True)
        st.metric("Pekan aktif", num(df[dm.WEEK].nunique()), border=True)
        st.metric("Komoditas", num(len(totals)), border=True)
        st.metric("Median ton", num(df.volume.median()*dm.TONS, 1), border=True,
                  help="Median volume total satu distrik per pekan aktif.")
    weekly = (df.groupby(dm.WEEK).volume.sum()*dm.TONS).rename("ton").reset_index()
    weekly["pekan"] = weekly[dm.WEEK].dt.strftime("%d-%m-%Y")
    weekly["berat"] = weekly.ton.map(lambda x:num(x, 2))
    top = totals.head(7).rename_axis("produk").reset_index(name="jumlah")
    top["nama"] = top.produk.map(short)
    wide, thin = st.columns([.57, .43])
    with wide, st.container(border=True, height="stretch"):
        st.markdown("**Volume pengiriman per pekan**")
        # Batang terpisah memperlihatkan jeda laporan tanpa mengisi pekan kosong dengan nol.
        line = cast(alt.Chart, alt.Chart(weekly).mark_bar(color=GREEN, cornerRadiusEnd=3)).encode(
            x=alt.X(f"{dm.WEEK}:T", title="Akhir pekan pelaporan", axis=alt.Axis(format="%m/%y", tickCount=5)),
            y=alt.Y("ton:Q", title="Ton metrik", axis=alt.Axis(labelExpr=AXIS_LABEL, tickCount=5)),
            tooltip=[alt.Tooltip("pekan:N", title="Selasa"), alt.Tooltip("berat:N", title="Ton")])
        st.altair_chart(line.properties(height=240), width="stretch", alt="Ton metrik per pekan aktif.")
        st.caption("Tanggal menunjukkan hari Selasa. Pekan tanpa laporan positif dibiarkan kosong.")
    with thin, st.container(border=True, height="stretch"):
        st.markdown("**Produk yang paling sering muncul**")
        top_chart = cast(alt.Chart, alt.Chart(top).mark_bar(color=BLUE, cornerRadiusEnd=4, size=18)).encode(
            y=alt.Y("nama:N", sort="-x", title=None, axis=alt.Axis(labelLimit=150)),
            x=alt.X("jumlah:Q", title="Distrik–pekan", axis=alt.Axis(labelExpr=AXIS_LABEL, tickMinStep=1, tickCount=4)),
            tooltip=[alt.Tooltip("produk:N", title="USDA"),alt.Tooltip("jumlah:Q", title="Frekuensi")])

        st.altair_chart(top_chart.properties(height=240), width="stretch", alt="Komoditas teratas menurut frekuensi.")
        st.caption("Setiap produk dihitung sekali per distrik–pekan, berapa pun volumenya.")
    small = df[dm.KEY + ["segmen", "hari", "jenis", "volume"]].sort_values(dm.WEEK, ascending=False)
    small = small.rename(columns={dm.WEEK:"akhir_pekan", "volume":"tenkunits", "district":"distrik"})
    small["ton"] = small.tenkunits * dm.TONS
    with st.expander("Rincian distrik dan pekan"):
        st.dataframe(small.round({"tenkunits":4, "ton":4}), hide_index=True, alt="Profil lengkap menurut distrik dan pekan.")
    download(small, "Unduh riwayat terfilter", "riwayat_distrik")


def diagnostics(model, signature):
    folds, min_ari = check_folds(signature, model)
    k2 = folds.loc[folds.k.eq(2)].copy()
    train = model.tuning.iloc[0]
    n_train = model.weekly.masa.eq("Latih").sum()
    n_test = len(model.weekly) - n_train
    st.subheader("Seberapa stabil hasilnya?", anchor=False)
    st.write(f"Model dilatih pada **{num(n_train)} distrik–pekan** tahun 2024–2025. "
             f"Pengujian memakai **{num(n_test)} distrik–pekan** tahun 2026 tanpa melatih ulang model.")
    with st.grid(3, min_column_width=195):
        st.metric("Silhouette uji", num(model.test["silhouette"], 4), border=True,
                  delta="Latih " + num(train.silhouette, 4), delta_arrow="off", delta_color="off",
                  help="Semakin tinggi semakin baik. Maksimal 2.000 pengamatan acak, seed 42.")
        st.metric("Davies–Bouldin uji", num(model.test["dbi"], 4), border=True,
                  delta="Latih " + num(train.dbi, 4), delta_arrow="off", delta_color="off",
                  help="Semakin rendah semakin baik. Dihitung dari seluruh pengamatan.")
        st.metric("Konsistensi klaster", num(min_ari, 4), border=True,
                  delta="ARI minimum · 5 percobaan", delta_arrow="off", delta_color="off",
                  help="Adjusted Rand Index mengukur kesamaan kelompok ketika inisialisasi diubah. Nilai 1 berarti sama.")
    st.markdown(f"Silhouette turun **{num(train.silhouette-model.test['silhouette'], 4)}**. "
                "Pemisahan dua kelompok cukup konsisten, tetapi beberapa aturan produk berubah antarperiode.")
    focus = st.segmented_control("Daftar aturan", ["Prioritas", "Semua aturan", "Wilson"],
                                 default="Prioritas", key="rule_view", persist_state="session")
    method = {"Prioritas": "konsisten", "Wilson": "wilson"}.get(focus, "awal")
    if method == "konsisten":
        st.caption("Prioritas memakai aturan yang lolos pada sedikitnya tiga dari empat triwulan latih terakhir.")
    elif method == "wilson":
        st.caption("Pembanding Wilson memakai batas bawah support dan confidence untuk membatasi aturan yang jarang muncul.")
    else:
        st.caption("Semua aturan yang lolos saat pelatihan dengan batas 2%, 70% dan 1,20.")
    plot = k2[["triwulan"]].copy()
    for seg in dm.SEGMENTS:
        plot[seg] = k2[seg if method == "awal" else f"{seg}_{method}"]
    a, b = st.columns(2)
    with a, st.container(border=True, height="stretch"):
        st.markdown("**Aturan yang tetap lolos pada 2026**")
        for seg, df in model.pairs.items():
            pool = df if method == "awal" else df.loc[df[method]]
            ratio = float(pool.lolos.mean()) if len(pool) else 0.0
            st.progress(ratio, text=f"{seg}  ·  **{pct(ratio, 2)}**  ({num(pool.lolos.sum())} dari {num(len(pool))})")
        st.caption("Global menggabungkan semua tingkat aktivitas. Setiap daftar memiliki jumlah aturan berbeda.")
    with b, st.container(border=True, height="stretch"):
        st.markdown("**Ketahanan aturan per triwulan 2025**")
        long = plot.melt(id_vars=["triwulan"], value_vars=list(dm.SEGMENTS),
                       var_name="segmen", value_name="proporsi")
        trend = cast(alt.Chart, alt.Chart(long).mark_bar(cornerRadiusEnd=3)).encode(
            xOffset=alt.XOffset("segmen:N", sort=list(dm.SEGMENTS)),
            x=alt.X("triwulan:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("proporsi:Q", title=None, scale=alt.Scale(domain=[0, 1]),
                    axis=alt.Axis(format=".0%", tickCount=4)),
            color=alt.Color("segmen:N", scale=alt.Scale(domain=list(dm.SEGMENTS),range=[GREEN, AMBER, BLUE]),
                            legend=alt.Legend(title=None, orient="top", columns=3, offset=8, columnPadding=10)),
            tooltip=[alt.Tooltip("triwulan:N", title="Triwulan"), alt.Tooltip("segmen:N", title="Kelompok"),
                     alt.Tooltip("proporsi:Q", format=".2%", title="Lolos")])
        st.altair_chart(trend.properties(height=218), width="stretch",
                        alt="Proporsi aturan yang tetap lolos pada setiap triwulan validasi 2025.")
        st.caption(f"Rata-rata Padat {pct(plot.Padat.mean())}, Ringan {pct(plot.Ringan.mean())}, "
                   f"Global {pct(plot.Global.mean())}.")
    st.info("Lima aturan prioritas Ringan lolos pada gabungan data 2026, tetapi hanya satu yang lolos "
            "pada triwulan kedua. Tetap periksa daftar kiriman secara manual.", icon=":material/fact_check:")
    with st.expander("Dampak penyaringan dan jumlah aturan yang tersisa"):
        st.write("Penyaringan mengurangi jumlah saran. Persentase kelulusan yang lebih tinggi berlaku "
                 "hanya untuk aturan yang tersisa. Sebagian aturan berguna ikut tersisih.")
        result = pd.read_csv(ROOT / "hasil" / "uji_2026.csv")
        subset = result.loc[result.metode.eq(method)]
        annual = subset.loc[subset.periode.eq("2026")].copy()
        table = annual[["kelompok", "awal", "dipilih", "bertahan", "produk"]].copy()
        table.columns = ["Kelompok", "Aturan awal", "Dipilih", "Lolos uji", "Produk utama"]
        table["Cakupan"] = annual.cakupan.map(lambda x: pct(x, 2))
        st.dataframe(table, hide_index=True, alt="Jumlah aturan pilihan dibandingkan jumlah aturan awal.")
        st.markdown("**Jumlah yang bertahan tiap triwulan 2026**")
        quarterly = subset.loc[subset.periode.ne("2026")].copy()
        quarterly["periode"] = "T" + quarterly.periode.str[-1]
        quarterly["lolos"] = quarterly.bertahan.map(num) + " / " + quarterly.dipilih.map(num)
        st.dataframe(quarterly.pivot(index="periode", columns="kelompok", values="lolos")
                     .rename_axis("Triwulan").reset_index(), hide_index=True,
                     alt="Jumlah aturan yang bertahan dari daftar tetap tiap triwulan 2026.")
        st.caption("T4 berakhir pada 15 Desember. Tidak ada pelatihan ulang selama pengujian ini.")
        download(result, "Unduh perbandingan 2026", "evaluasi_2026")
    with st.expander("Mengapa memakai volume mingguan dan aturan prioritas?"):
        clusters = pd.read_csv(ROOT / "hasil" / "klaster_2025.csv")
        clusters["gap"] = (clusters.silhouette_latih - clusters.silhouette).abs()
        summary = clusters.groupby("model")[["silhouette", "dbi", "gap"]].mean().sort_values(
            "silhouette", ascending=False).reset_index()
        summary.columns = ["Model", "Silhouette", "DBI", "Selisih absolut"]
        st.dataframe(summary.round(4), hide_index=True, alt="Rata-rata dari empat triwulan validasi 2025.")
        st.write("K-Means harian memisahkan kelompok sedikit lebih baik. Namun, sebelum penyaringan, "
                 "rata-rata aturan Ringan yang bertahan turun dari 34,45% menjadi 19,69%. "
                 "Volume mingguan memberikan hasil yang lebih konsisten untuk pasangan produk.")
        st.caption("Semua pemisahan diukur pada skala volume mingguan dan hari aktif yang sama. "
                   "Ward memakai pusat kelompok terdekat untuk data baru. Selisih absolut membandingkan "
                   "Silhouette latih dan validasi. Semua angka di tabel ini berasal dari periode sebelum 2026.")
        valid = pd.read_csv(ROOT / "hasil" / "validasi_2025.csv")
        by_method = valid.loc[valid.fitur.eq("Mingguan")].groupby(
            ["metode", "kelompok"]).proporsi.mean().unstack()
        by_method.index = by_method.index.map({"awal":"Semua", "konsisten":"Prioritas", "wilson":"Wilson"})
        st.markdown("**Rata-rata aturan yang bertahan per triwulan 2025**")
        st.dataframe(by_method.map(lambda x: pct(x, 2)).rename_axis("Daftar").reset_index(),
                     hide_index=True, alt="Perbandingan tiga cara memilih aturan pada data 2025.")
        st.caption("Prioritas memberi hasil terbaik untuk Padat dan Ringan. Wilson unggul pada Global. "
                   "Nilai ini mengukur ketahanan aturan, bukan akurasi prediksi.")
        download(valid, "Unduh perbandingan metode", "metode_2025")
    with st.expander("Pemilihan jumlah klaster dan uji waktu"):
        st.write("K-Means membandingkan 2–5 klaster dengan 20 inisialisasi per kandidat. "
                 "Kriteria utama adalah Silhouette latih tertinggi. Dua klaster menang pada tiga "
                 "triwulan validasi. Tiga klaster unggul tipis pada triwulan terakhir. "
                 "Jika memakai DBI latih saja, empat klaster akan terpilih.")
        tune = model.tuning.set_index("k").join(folds.pivot(index="k", columns="triwulan", values="silhouette"))
        tune = tune.rename(columns={"silhouette":"Silhouette latih", "dbi":"DBI latih"})
        st.dataframe(tune.reset_index().round(4), hide_index=True,
                     alt="Silhouette dan DBI saat latih serta Silhouette triwulanan untuk setiap k.")
        st.caption("T1–T4 menampilkan Silhouette pada triwulan berikutnya. Setiap putaran melatih ulang "
                   "skala, klaster, dan aturan dari awal 2024 sampai sebelum triwulan evaluasi.")
        download(folds, "Unduh hasil validasi", "validasi_triwulan")
    with st.expander("Data, asumsi, dan keterbatasan"):
        st.write(f"Dari {num(model.records[0])} baris sumber, {num(model.records[1])} memuat volume positif "
                 "yang valid. Volume ditransformasi dengan log(1 + volume) dan distandardisasi bersama "
                 "jumlah hari aktif menggunakan data latih. Median volume latih menentukan nama tiap segmen.")
        st.write("Apriori memeriksa pasangan produk dengan support minimal 2%, confidence 70% dan lift 1,20. "
                 "Aturan yang sama diperiksa ulang pada periode berikutnya. Karena tidak ada label target, "
                 "hasil dievaluasi berdasarkan pemisahan klaster dan ketahanan aturan.")
        st.write("Sebanyak 114 dari 121 distrik uji juga muncul saat pelatihan. Data 2026 belum mencakup "
                 "satu tahun penuh dan sudah diperiksa pada analisis awal. Untuk penerapan baru, uji ulang "
                 "pada pekan dan distrik yang belum pernah diamati.")


def main():
    st.set_page_config(page_title="Pola pengiriman sayuran", page_icon=":material/local_shipping:",
                       layout="wide", initial_sidebar_state="collapsed")
    with st.container(horizontal=True, gap="small", vertical_alignment="center"):
        st.image(str(ROOT / "aset" / "sayuran.png"), width=68, alt="Peti sayuran berisi kembang kol dan brokoli")
        with st.container(gap=None, width="stretch"):
            st.title("Pola pengiriman sayuran", anchor=False)
            st.caption("USDA  ·  Truk berpendingin  ·  2024–2026")
    if not DATA.exists():
        st.error("Letakkan volume_usda.csv.gz di folder Dataset atau di samping streamlit_app.py, lalu muat ulang halaman.")
        return
    signature = (DATA.stat().st_size, DATA.stat().st_mtime_ns, Path(dm.__file__).stat().st_mtime_ns,
                 Path(prioritas.__file__).stat().st_mtime_ns)
    try:
        model = load_analysis(signature)
    except (ValueError, OSError, KeyError) as error:
        st.error(f"Data USDA tidak dapat diproses. {error}")
        return
    sim, pairs, history, test = st.tabs(TABS, key="page", on_change="rerun")
    if sim.open:
        with sim:
            simulate(model)
    if pairs.open:
        with pairs:
            explore_pairs(model)
    if history.open:
        with history:
            explore_history(model)
    if test.open:
        with test:
            diagnostics(model, signature)
    st.caption(f"[USDA AMS · Refrigerated Truck Volumes]({SOURCE})  ·  Sampai 15 Desember 2026. "
               "Satu pengamatan mencakup semua pengiriman dari satu distrik selama satu pekan.")


if __name__ == "__main__":
    main()
