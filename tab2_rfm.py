"""TAB 2 – PHÂN KHÚC RFM VÀ CẢNH BÁO RỜI BỎ (cấp vĩ mô: không hiển thị từng khách hàng)."""
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from ham_chung import (THU_TU_NHOM, GOI_Y_CHAM_SOC, tom_tat_phan_khuc, phan_bo_canh_bao,
                        tom_tat_canh_bao, ty_le_quay_lai_theo_nhom, chien_luoc_theo_nhom, the_kpi_html,
                        the_chien_luoc_html, tieu_de_khoi_html, dinh_dang_bieu_do, vn,
                        MAU_NHOM, MAU_CANH_BAO)
MAU_THE_NHOM = {"Trung thành": "xanh_la", "Tiềm năng": "xanh_duong", "Có nguy cơ rời bỏ": "cam", "Lâu chưa quay lại": "hong"}
def khung():
    """Khung trắng bo góc chứa một biểu đồ."""
    try:
        return st.container(border=True)
    except TypeError:
        return st.container()
@st.cache_data
def nap_kiem_chung(du_lieu):
    return ty_le_quay_lai_theo_nhom(du_lieu)
def hien_thi(df, rfm, luat):
    tk = tom_tat_phan_khuc(rfm)
    vip = int((rfm["nhom_chi_tiet"] == "VIP").sum())
    cb = tom_tat_canh_bao(rfm)
    # ---------------- Thẻ KPI: 4 nhóm RFM + VIP ----------------
    cot = st.columns(4)
    for c, nhom in zip(cot[:4], THU_TU_NHOM):
        c.markdown(the_kpi_html(nhom, f"{vn(tk.loc[nhom, 'so_khach'])} khách",
                                f"{vn(tk.loc[nhom, 'ty_trong_khach'], 1)}% khách · {vn(tk.loc[nhom, 'ty_trong_doanh_thu'], 1)}% doanh thu",
                                MAU_THE_NHOM[nhom]), unsafe_allow_html=True)
    st.caption(f"Trong đó VIP (nhóm con của Trung thành): {vn(vip)} khách")
    # ---------------- Hàng 1: tỷ trọng khách/doanh thu + cảnh báo ----------------
    a, b = st.columns(2)
    with a, khung():
        st.markdown(tieu_de_khoi_html("Tỷ trọng khách và doanh thu theo phân khúc", "Phân khúc nhỏ nhưng chiếm doanh thu lớn là nhóm cần bảo vệ trước"), unsafe_allow_html=True)
        y = np.arange(4)
        fig, ax = plt.subplots(figsize=(6.2, 3.6))
        ax.barh(y + 0.19, tk["ty_trong_khach"][::-1], height=0.36, color="#93C5FD", label="% khách")
        ax.barh(y - 0.19, tk["ty_trong_doanh_thu"][::-1], height=0.36, color="#1D4ED8", label="% doanh thu")
        for i, (k_, d_) in enumerate(zip(tk["ty_trong_khach"] [::-1], tk["ty_trong_doanh_thu"][::-1])):
            ax.text(k_, i + 0.19, f" {vn(k_, 1)}%", va="center", fontsize=8.5, color="#374151")
            ax.text(d_, i - 0.19, f" {vn(d_, 1)}%", va="center", fontsize=8.5, color="#374151")
        ax.set_yticks(y)
        ax.set_yticklabels(THU_TU_NHOM[::-1])
        ax.set_xlim(0, max(tk["ty_trong_khach"].max(), tk["ty_trong_doanh_thu"].max()) * 1.18)
        dinh_dang_bieu_do(ax, "x")
        ax.legend(frameon=False, fontsize=9, loc="lower right")
        st.pyplot(fig)
        plt.close(fig)
    with b, khung():
        st.markdown(tieu_de_khoi_html("Khả năng quay lại trong từng phân khúc",
                                        f"{vn(cb['so_khach_cao'])} khách ít khả năng quay lại ({vn(cb['ty_le_khach_cao'] * 100, 1)}% khách, giữ {vn(cb['ty_trong_chi_cao'] * 100, 1)}% tổng chi)"), unsafe_allow_html=True)
        pa = phan_bo_canh_bao(rfm)
        ty = pa.div(pa.sum(axis=1), axis=0) * 100
        fig, ax = plt.subplots(figsize=(6.2, 3.6))
        trai = np.zeros(len(ty))
        for muc in ["CAO", "Không"]:
            ax.barh(ty.index[::-1], ty[muc][::-1], left=trai[::-1], color=MAU_CANH_BAO[muc], height=0.55, label="Quay lại thấp" if muc == "CAO" else "Quay lại cao hơn")
            for i, (v, l) in enumerate(zip(ty[muc][::-1], trai[::-1])):
                if v >= 7:
                        ax.text(l + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=9, color="white", fontweight="bold")
            trai = trai + ty[muc].values
        ax.set_xlim(0, 100)
        dinh_dang_bieu_do(ax, "x")
        ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
        st.pyplot(fig)
        plt.close(fig)
    for o, cot_, ten in zip(st.columns(2), ["so_khach", "doanh_thu"], ["Cơ cấu khách theo phân khúc", "Cơ cấu doanh thu theo phân khúc"]):
        with o, khung():
            st.markdown(tieu_de_khoi_html(ten), unsafe_allow_html=True)
            fig, ax = plt.subplots(figsize=(6, 3))
            phan, _, _ = ax.pie(tk[cot_], colors=[MAU_NHOM[n] for n in THU_TU_NHOM], autopct="%1.1f%%", pctdistance=0.75, startangle=90, wedgeprops=dict(edgecolor="white"), textprops=dict(fontsize=8, color="white", fontweight="bold"))
            ax.legend(phan, THU_TU_NHOM, frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1, 0.5))
            st.pyplot(fig)
            plt.close(fig)
    # ---------------- Hàng 2: điểm R/F/M + kiểm chứng ----------------
    a, b = st.columns([3, 2])
    with a, khung():
        st.markdown(tieu_de_khoi_html("Chỉ số trung bình theo phân khúc", "R: số ngày chưa quay lại · F: số đơn · M: tổng chi (USD). Mỗi màu là một phân khúc"), unsafe_allow_html=True)
        fig, axes = plt.subplots(1, 3, figsize=(9, 3.2))
        ten_ngan = ["Nguy\ncơ", "Tiềm\nnăng", "Trung\nthành", "Lâu\nchưa"]
        for ax, cot_, ten, so_le in zip(axes, ["R_tb", "F_tb", "M_tb"], ["R – ngày chưa mua", "F – số đơn", "M – tổng chi (USD)"], [0, 1, 0]):
            ax.bar(range(4), tk[cot_].values, color=[MAU_NHOM[n] for n in THU_TU_NHOM], width=0.65)
            for i, v in enumerate(tk[cot_].values):
                ax.text(i, v, vn(v, so_le), ha="center", va="bottom", fontsize=8.5, color="#374151")
            ax.set_title(ten, fontsize=10, color="#374151")
            ax.set_xticks(range(4))
            ax.set_xticklabels(ten_ngan, fontsize=7.5)
            ax.set_ylim(0, tk[cot_].max() * 1.18)
            dinh_dang_bieu_do(ax)
        st.pyplot(fig)
        plt.close(fig)
    with b, khung():
        tl, chung = nap_kiem_chung(df)
        st.markdown(tieu_de_khoi_html("Kiểm chứng: tỷ lệ giữ chân theo phân khúc", "Tính nhóm tại 30/09/2020, xem tỷ lệ khách quay lại sau đó"), unsafe_allow_html=True)
        fig, ax = plt.subplots(figsize=(5.2, 3.2))
        ax.bar(range(4), tl.values * 100, color=[MAU_NHOM[n] for n in THU_TU_NHOM], width=0.6)
        for i, v in enumerate(tl.values * 100):
            ax.text(i, v, f"{vn(v, 1)}%", ha="center", va="bottom", fontsize=9, color="#374151")
        ax.axhline(chung * 100, color="#6B7280", ls="--", lw=1.2)
        ax.text(3.45, chung * 100, f"Chung {vn(chung * 100, 1)} %", ha="right", va="bottom", fontsize=8.5, color="#6B7280")
        ax.set_xticks(range(4))
        ax.set_xticklabels(["Nguy cơ\nrời bỏ", "Tiềm\nnăng", "Trung\nthành", "Lâu chưa\nquay lại"], fontsize=8.5)
        dinh_dang_bieu_do(ax)
        st.pyplot(fig)
        plt.close(fig)
    # ---------------- Thẻ chiến lược chăm sóc và gợi ý mua kèm ----------------
    st.markdown(tieu_de_khoi_html("Chiến lược chăm sóc và gợi ý mua kèm theo phân khúc", "Mỗi thẻ gồm hành động chăm sóc và combo nên đẩy cho nhóm"), unsafe_allow_html=True)
    cl = chien_luoc_theo_nhom(df, rfm, luat)
    for c, nhom in zip(st.columns(4), THU_TU_NHOM):
        dong = [f"<b>Chăm sóc:</b> {GOI_Y_CHAM_SOC[nhom]}"]
        if nhom in cl:
            m = cl[nhom]
            dong.append(f"<b>Thiết bị phổ biến:</b> {m['thiet_bi']} ({vn(m['ty_le'] * 100)}% khách nhóm từng mua)")
            if m["combo_tb"]:
                dong.append(f"<b>Combo nên đẩy:</b> {m['combo_tb']} + {m['combo_pk']} (lift {vn(m['combo_lift'], 1)}, {vn(m['combo_ty_le'] * 100)}% khách nhóm có {m['combo_tb']})")
        dong.append(f"<b>Quy mô:</b> {vn(tk.loc[nhom, 'so_khach'])} khách · {vn(tk.loc[nhom, 'ty_trong_doanh_thu'], 1)} % doanh thu")
        c.markdown(the_chien_luoc_html(nhom, MAU_NHOM[nhom], dong), unsafe_allow_html=True)
    st.caption("Khách VIP (nhóm con của Trung thành): " + GOI_Y_CHAM_SOC["VIP"])


