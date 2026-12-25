"""TAB 3 – GỢI Ý MUA KÈM (theo nhóm hàng và thương hiệu, không lộ khách hàng)."""
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from ham_chung import (tinh_luat, ma_tran_mua_kem, combo_manh_nhat, cap_thuong_hieu_mua_kem, goi_y, danh_gia_hit_rate,
                       the_kpi_html, the_chien_luoc_html, tieu_de_khoi_html, dinh_dang_bieu_do, vn)


def khung():
    """Khung trắng bo góc chứa một biểu đồ."""
    try:
        return st.container(border=True)
    except TypeError:
        return st.container()


def hien_bang(bang):
    """Hiển thị bảng full chiều rộng, ẩn cột chỉ số."""
    try:
        st.dataframe(bang, hide_index=True, width="stretch")
    except Exception:
        st.dataframe(bang, hide_index=True, use_container_width=True)


@st.cache_data
def nap_hit_rate(du_lieu):
    return danh_gia_hit_rate(du_lieu)


@st.cache_data
def nap_luat_theo_don(du_lieu):
    return tinh_luat(du_lieu, "order_id")


def hien_thi(df, luat):
    theo_don = st.radio("Tính mua kèm theo", ["Cùng một khách", "Cùng một đơn"], horizontal=True) == "Cùng một đơn"
    if theo_don:
        luat = nap_luat_theo_don(df)
    don_vi = "đơn" if theo_don else "khách"
    st.caption("Lift 2 nghĩa là hai món được mua cùng nhau gấp 2 lần so với ngẫu nhiên.")
    tat_ca = combo_manh_nhat(luat, None)
    if len(tat_ca) == 0:
        st.warning("Chưa đủ dữ liệu mua kèm.")
        return
    # ---------------- Số liệu nền ----------------
    vai_tro = df.groupby("order_id")["role"].agg(lambda s: {"device", "accessory"} <= set(s))
    so_don_ca_hai, so_don = int(vai_tro.sum()), len(vai_tro)
    combo = tat_ca.head(8)
    so_cap_manh = int((tat_ca["lift"] >= 1.5).sum())          # đếm trên TẤT CẢ cặp, không chỉ top 8
    tot_nhat = combo.iloc[0]
    hit = nap_hit_rate(df)
    so_danh_gia = hit.attrs["so_khach_danh_gia"]
    hit_luat = hit.loc["Luật mua kèm (confidence)", "hit@3"]
    hit_pho_bien = hit.loc["Phổ biến nhất", "hit@3"]
    # ---------------- Hàng thẻ KPI ----------------
    the = [("Đơn có cả thiết bị và phụ kiện", f"{vn(so_don_ca_hai / so_don * 100, 1)}%", f"{vn(so_don_ca_hai)} / {vn(so_don)} đơn: còn nhiều dư địa bán kèm", "xanh_duong"),
           ("Cặp mua kèm liên quan mạnh", f"{so_cap_manh} cặp", "Thiết bị → phụ kiện có lift ≥ 1,5", "tim"),
           ("Cặp lift cao nhất", f"{tot_nhat['item_type_a']} → {tot_nhat['item_type_b']}", f"Lift {vn(tot_nhat['lift'], 2)} · {vn(tot_nhat['confidence'] * 100)}% {don_vi} có {tot_nhat['item_type_a']} mua thêm", "xanh_la"),
           ("Kiểm tra gợi ý (hit@3)", vn(hit_luat, 2) if so_danh_gia else "—", f"Gợi ý phổ biến: {vn(hit_pho_bien, 2)}" if so_danh_gia else "Chưa đủ dữ liệu", "cam")]
    for cot, (nhan, gia_tri, ghi_chu, mau) in zip(st.columns(4), the):
        cot.markdown(the_kpi_html(nhan, gia_tri, ghi_chu, mau), unsafe_allow_html=True)
    # ---------------- Hàng 1: ma trận + combo mạnh nhất ----------------
    a, b = st.columns([3, 2])
    with a, khung():
        st.markdown(tieu_de_khoi_html("Ma trận thiết bị chính × phụ kiện", f"Ô ghi: % {don_vi} có thiết bị cũng mua phụ kiện · hệ số lift (×). Lift > 1: đi cùng nhau nhiều hơn ngẫu nhiên"), unsafe_allow_html=True)
        mc, ml = ma_tran_mua_kem(luat, "confidence"), ma_tran_mua_kem(luat, "lift")
        fig, ax = plt.subplots(figsize=(8, 3.8))
        ax.imshow(mc.values * 100, cmap="Blues", aspect="auto", vmin=0, vmax=max(30, mc.values.max() * 100))
        ax.set_xticks(range(len(mc.columns)))
        ax.set_xticklabels(mc.columns, rotation=35, ha="right", fontsize=9)
        ax.set_yticks(range(len(mc.index)))
        ax.set_yticklabels(mc.index, fontsize=9)
        for i in range(mc.shape[0]):
            for j in range(mc.shape[1]):
                if mc.values[i, j] > 0:
                    dam = mc.values[i, j] * 100 > 15
                    ax.text(j, i, f"{mc.values[i, j] * 100:.0f}%\n×{ml.values[i, j]:.2f}", ha="center", va="center", fontsize=8,
                            color="white" if dam else "#374151", fontweight="bold" if ml.values[i, j] >= 1.5 else None)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        st.pyplot(fig)
        plt.close(fig)
    with b, khung():
        st.markdown(tieu_de_khoi_html("Combo có lift cao nhất", "Xanh lá: mạnh (≥ 1,5) · xanh dương: nhẹ (≥ 1) · xám: dưới 1"), unsafe_allow_html=True)
        c = combo.head(6)[::-1]
        fig, ax = plt.subplots(figsize=(5.2, 3.8))
        ax.barh([f"{x} → {y}" for x, y in zip(c["item_type_a"], c["item_type_b"])], c["lift"],
                color=["#10B981" if v >= 1.5 else "#2563EB" if v >= 1 else "#9CA3AF" for v in c["lift"]], height=0.6)
        for y, v in enumerate(c["lift"]):
            ax.text(v, y, f"   ×{v:.2f}", va="center", fontsize=9, color="#374151")
        ax.axvline(1, color="#9CA3AF", ls="--", lw=1)
        ax.set_xlim(0, c["lift"].max() * 1.2)
        dinh_dang_bieu_do(ax, "x")
        st.pyplot(fig)
        plt.close(fig)
    # ---------------- Hàng 2: chọn nhóm thiết bị + cặp thương hiệu ----------------
    a, b = st.columns(2)
    with a, khung():
        st.markdown(tieu_de_khoi_html("Gợi ý phụ kiện theo nhóm thiết bị", "Chọn một nhóm thiết bị để xem phụ kiện nên bán kèm"), unsafe_allow_html=True)
        thiet_bi = sorted(luat[luat["vai_tro_a"] == "device"]["item_type_a"].unique().tolist())
        mac_dinh = thiet_bi.index("monitor") if "monitor" in thiet_bi else 0
        loai = st.selectbox("Nhóm thiết bị", thiet_bi, index=mac_dinh)
        gy = goi_y(luat, loai, 5)
        if len(gy) == 0:
            st.info("Chưa đủ dữ liệu mua kèm cho nhóm này.")
        else:
            fig, ax = plt.subplots(figsize=(6, 2.6))
            g = gy[::-1]
            ax.barh(g["phu_kien_goi_y"], g["confidence"] * 100, color=["#10B981" if v >= 1.5 else "#2563EB" if v >= 1 else "#9CA3AF" for v in g["lift"]], height=0.6)
            for y, (v, lf) in enumerate(zip(g["confidence"] * 100, g["lift"])):
                ax.text(v, y, f"   {v:.0f}% · ×{lf:.2f}", va="center", fontsize=9, color="#374151")
            ax.set_xlim(0, (g["confidence"] * 100).max() * 1.35)
            dinh_dang_bieu_do(ax, "x")
            st.pyplot(fig)
            plt.close(fig)
            bang = gy.rename(columns={"phu_kien_goi_y": "Phụ kiện gợi ý", "danh_gia": "Đánh giá"})
            bang[f"% {don_vi} mua kèm"] = (gy["confidence"] * 100).round(0)
            bang["Lift"] = gy["lift"].round(2)
            hien_bang(bang[["Phụ kiện gợi ý", f"% {don_vi} mua kèm", "Lift", "Đánh giá"]])
    with b, khung():
        st.markdown(tieu_de_khoi_html("Cặp thương hiệu hay được mua cùng đơn", "Thương hiệu thiết bị + thương hiệu phụ kiện (số lượt ghép trong cùng đơn)"), unsafe_allow_html=True)
        cap = cap_thuong_hieu_mua_kem(df, 8)[::-1]
        if len(cap) == 0:
            st.info("Chưa có đơn nào đủ thông tin thương hiệu để ghép cặp.")
        else:
            fig, ax = plt.subplots(figsize=(6, 3.9))
            ax.barh([f"{x} + {y}" for x, y in zip(cap["brand_tb"], cap["brand_pk"])], cap["so_cap"],
                    color=plt.cm.Purples(np.linspace(0.4, 0.9, len(cap))), height=0.62)
            for y, v in enumerate(cap["so_cap"]):
                ax.text(v, y, f"   {vn(v)}", va="center", fontsize=9, color="#374151")
            ax.set_xlim(0, cap["so_cap"].max() * 1.15)
            dinh_dang_bieu_do(ax, "x")
            st.pyplot(fig)
            plt.close(fig)
    # ---------------- Hàng 3: đánh giá gợi ý + thẻ chiến lược ----------------
    a, b = st.columns([2, 3])
    with a, khung():
        st.markdown(tieu_de_khoi_html("Đánh giá cách gợi ý (hit@3)", "Tỷ lệ gợi ý trúng khi kiểm tra theo thời gian (học đến 30/09, kiểm tra sau đó; tính theo khách)"), unsafe_allow_html=True)
        if not so_danh_gia:
            st.info("Chưa đủ khách để đánh giá.")
        else:
            fig, ax = plt.subplots(figsize=(5.2, 2.9))
            h3 = hit["hit@3"]
            ax.bar(["Phổ biến\nnhất", "Luật\n(confidence)", "Luật\n(lift > 1)"], h3.values, color=["#9CA3AF", "#2563EB", "#8B5CF6"], width=0.55)
            for i, v in enumerate(h3.values):
                ax.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=10, color="#374151")
            ax.set_ylim(0, 1.08)
            dinh_dang_bieu_do(ax)
            st.pyplot(fig)
            plt.close(fig)
            nhan_xet = "vượt" if hit_luat > hit_pho_bien else "chưa vượt"
            st.caption(f"Đánh giá trên {vn(so_danh_gia)} khách. Luật mua kèm (confidence) {nhan_xet} gợi ý phổ biến.")
    with b:
        st.markdown(tieu_de_khoi_html("Đề xuất bán kèm cho quản lý", "Rút ra từ các số liệu bên trên"), unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        top = combo[combo["lift"] > 1].head(3)
        c1.markdown(the_chien_luoc_html("Combo nên ưu tiên", "#10B981",
                    [f"<b>{r['item_type_a']} + {r['item_type_b']}</b>: {vn(r['confidence'] * 100)}% {don_vi} mua kèm, lift {vn(r['lift'], 2)}" for _, r in top.iterrows()]
                    or ["Chưa có cặp nào có lift > 1."]), unsafe_allow_html=True)
        luu_y = [f"Chỉ {vn(so_don_ca_hai / so_don * 100, 1)}% đơn có cả thiết bị và phụ kiện: tập trung bán kèm ngay khi khách đặt thiết bị chính."]
        pho_bien = tat_ca.loc[tat_ca["so_chung"].idxmax()]
        if pho_bien["lift"] < 1:
            luu_y.insert(0, f"{pho_bien['item_type_a']} + {pho_bien['item_type_b']} là cặp xuất hiện nhiều nhất nhưng lift nhỏ hơn 1: bán như hàng thường, không coi là combo mạnh.")
        c2.markdown(the_chien_luoc_html("Lưu ý khi bán", "#F59E0B", luu_y), unsafe_allow_html=True)
