"""TAB 4 – DỰ BÁO NGUY CƠ RỜI BỎ (trên giao diện chỉ có số tổng hợp; danh sách khách chỉ có trong file CSV)."""
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from ham_chung import (tom_tat_nguy_co, phan_bo_nguy_co_theo_nhom, he_so_mo_hinh, danh_sach_nguy_co_cao,
                       the_kpi_html, the_chien_luoc_html, tieu_de_khoi_html, dinh_dang_bieu_do, vn, MAU_NGUY_CO)

MUC = ["THẤP", "CAO"]
TEN_MUC = {"THẤP": "Quay lại cao hơn", "CAO": "Quay lại thấp"}


def khung():
    """Khung trắng bo góc chứa một biểu đồ."""
    try:
        return st.container(border=True)
    except TypeError:
        return st.container()


def khoi_tai_danh_sach(rfm, bang_hien_tai):
    """Khối nổi bật dưới hàng thẻ KPI: số tổng hợp + nút tải CSV (luôn theo mốc hiện tại)."""
    phan_tram = st.slider("Tỷ lệ khách ưu tiên trong nhóm CAO (%)", 5, 100, 10, step=5)
    ds = danh_sach_nguy_co_cao(bang_hien_tai, rfm, phan_tram / 100)
    st.markdown(
        '<style>.stDownloadButton button { background:#DC2626; border:0; border-radius:12px; padding:12px 28px; '
        'box-shadow:0 6px 16px rgba(220,38,38,.35); } .stDownloadButton button:hover { background:#B91C1C; } '
        '.stDownloadButton button p { color:#FFFFFF !important; font-weight:700; font-size:1.02rem; }</style>'
        '<div style="background:#FFF1F2; border:2px solid #F43F5E; border-left:10px solid #DC2626; '
        'border-radius:16px; padding:18px 24px; margin-bottom:10px;">'
        '<div style="font-size:1.25rem; font-weight:800; color:#B91C1C;">Khách cần chăm sóc ngay</div>'
        f'<div style="font-size:.95rem; color:#6B7280;">Top {phan_tram}% ưu tiên trong nhóm CAO</div>'
        '<div style="display:flex; gap:48px; flex-wrap:wrap; margin-top:12px;">'
        '<div style="color:#374151;">Số khách'
        f'<div style="font-size:2.1rem; font-weight:800; color:#DC2626;">{vn(len(ds))}</div></div>'
        '<div style="color:#374151;">Tổng chi tiêu lịch sử'
        f'<div style="font-size:2.1rem; font-weight:800; color:#EA580C;">{vn(ds["M"].sum())} USD</div></div>'
        '</div></div>', unsafe_allow_html=True)
    xuat = ds.rename(columns={"nhom_chi_tiet": "Phân khúc", "R": "Ngày chưa mua", "F": "Số đơn", "M": "Tổng chi (USD)",
                              "xac_suat_roi_bo": "Xác suất không quay lại", "diem_uu_tien": "Điểm ưu tiên",
                              "hanh_dong": "Hành động"})
    st.download_button("Tải danh sách CSV", xuat.to_csv(index=False).encode("utf-8-sig"),
                       f"khach_uu_tien_top{phan_tram}.csv", "text/csv", disabled=ds.empty)


def hien_thi(rfm, kq, bang_hien_tai):
    moc = st.radio("Mốc dữ liệu", ["21/11/2020 (hiện tại)", "30/09/2020 (kiểm chứng)"], horizontal=True)
    kiem_chung = moc.startswith("30/09")
    bang = kq["bang"] if kiem_chung else bang_hien_tai
    ts = tom_tat_nguy_co(bang)
    tong_khach, tong_chi = ts["so_khach"].sum(), ts["tong_chi"].sum()
    # ---------------- Hàng thẻ KPI ----------------
    if kiem_chung:
        t3 = ("Quay lại thật: cao hơn / thấp", f"{vn(ts.loc['THẤP', 'ty_le_quay_lai'] * 100, 1)}% / {vn(ts.loc['CAO', 'ty_le_quay_lai'] * 100, 1)}%", "So sánh hai nhóm sau 30/09", "xanh_la")
    else:
        t3 = ("Xác suất quay lại trung bình", f"{vn(bang['p_quay_lai'].mean() * 100, 1)}%", "Ước tính cho 52 ngày tới", "xanh_la")
    the = [("Khả năng quay lại thấp", f"{vn(ts.loc['CAO', 'so_khach'])}", f"{vn(ts.loc['CAO', 'so_khach'] / tong_khach * 100, 1)}% khách hàng", "hong"),
           ("Chi tiêu lịch sử của nhóm CAO", f"{vn(ts.loc['CAO', 'tong_chi'], 2)} tr USD", f"{vn(ts.loc['CAO', 'tong_chi'] / tong_chi * 100, 1)}% tổng chi", "cam"),
           t3,
           ("Chất lượng mô hình (ROC-AUC)", vn(kq["auc"], 2), "Mức đoán ngẫu nhiên là 0,50", "xanh_duong")]
    for cot, (nhan, gia_tri, ghi_chu, mau) in zip(st.columns(4), the):
        cot.markdown(the_kpi_html(nhan, gia_tri, ghi_chu, mau), unsafe_allow_html=True)
    # ---------------- Khối khách cần chăm sóc (ngay dưới 4 thẻ) ----------------
    khoi_tai_danh_sach(rfm, bang_hien_tai)
    # ---------------- Hàng 1: tỷ lệ quay lại / số khách + ROC ----------------
    a, b = st.columns(2)
    with a, khung():
        if kiem_chung:
            st.markdown(tieu_de_khoi_html("Tỷ lệ quay lại theo mức nguy cơ", "Kiểm chứng: so dự báo tại 30/09 với việc khách thật sự quay lại (01/10–21/11)"), unsafe_allow_html=True)
            gia_tri = ts["ty_le_quay_lai"].values * 100
        else:
            st.markdown(tieu_de_khoi_html("Số khách theo mức nguy cơ", "Chấm điểm tại 21/11 (chưa biết kết quả tương lai)"), unsafe_allow_html=True)
            gia_tri = ts["so_khach"].values
        fig, ax = plt.subplots(figsize=(6, 3.4))
        ax.bar([TEN_MUC[m] for m in MUC], gia_tri, color=[MAU_NGUY_CO[m] for m in MUC], width=0.55)
        for i, v in enumerate(gia_tri):
            ax.text(i, v, f"{vn(v, 1)}%" if kiem_chung else vn(v), ha="center", va="bottom", fontsize=10, color="#374151")
        dinh_dang_bieu_do(ax)
        st.pyplot(fig)
        plt.close(fig)
    with b, khung(), st.expander("Chi tiết kỹ thuật"):
        st.markdown(tieu_de_khoi_html("Đường ROC của mô hình", "Càng cong về góc trên bên trái, mô hình càng phân biệt tốt (tập kiểm tra 30%)"), unsafe_allow_html=True)
        fig, ax = plt.subplots(figsize=(6, 3.4))
        ax.fill_between(kq["fpr"], kq["tpr"], color="#BFDBFE", alpha=0.55)
        ax.plot(kq["fpr"], kq["tpr"], color="#1D4ED8", lw=2.4, label=f"Mô hình (AUC = {vn(kq['auc'], 2)})")
        ax.plot([0, 1], [0, 1], "--", color="#9CA3AF", label="Đoán ngẫu nhiên")
        ax.set_xlabel("Tỷ lệ dương tính giả", fontsize=9, color="#6B7280")
        ax.set_ylabel("Tỷ lệ phát hiện đúng", fontsize=9, color="#6B7280")
        dinh_dang_bieu_do(ax, None)
        ax.legend(frameon=False, fontsize=9, loc="lower right")
        st.pyplot(fig)
        plt.close(fig)
    # ---------------- Hàng 2: phân bố xác suất + chi tiêu lịch sử theo mức ----------------
    a, b = st.columns(2)
    with a, khung():
        st.markdown(tieu_de_khoi_html("Phân bố xác suất quay lại", "Số khách theo xác suất (%), tô màu theo mức nguy cơ"), unsafe_allow_html=True)
        fig, ax = plt.subplots(figsize=(6, 3.4))
        gioi_han = np.linspace(0, min(40, bang["p_quay_lai"].max() * 100), 31)
        ax.hist([bang.loc[bang["muc_nguy_co"] == m, "p_quay_lai"] * 100 for m in MUC], bins=gioi_han, stacked=True,
                color=[MAU_NGUY_CO[m] for m in MUC], label=[TEN_MUC[m] for m in MUC])
        ax.set_xlabel("Xác suất quay lại (%, cắt ở 40%)", fontsize=9, color="#6B7280")
        dinh_dang_bieu_do(ax)
        ax.legend(frameon=False, fontsize=9, title="Mức nguy cơ", title_fontsize=9)
        st.pyplot(fig)
        plt.close(fig)
    with b, khung():
        st.markdown(tieu_de_khoi_html("Chi tiêu lịch sử theo mức nguy cơ", "Triệu USD khách đã chi: giá trị đang đứng sau mỗi mức nguy cơ"), unsafe_allow_html=True)
        fig, ax = plt.subplots(figsize=(6, 3.4))
        ax.bar([TEN_MUC[m] for m in MUC], ts["tong_chi"].values, color=[MAU_NGUY_CO[m] for m in MUC], width=0.55)
        for i, v in enumerate(ts["tong_chi"].values):
            ax.text(i, v, f"{vn(v, 2)}\n({vn(v / tong_chi * 100, 0)}%)", ha="center", va="bottom", fontsize=9.5, color="#374151")
        ax.set_ylim(0, ts["tong_chi"].max() * 1.25)
        dinh_dang_bieu_do(ax)
        st.pyplot(fig)
        plt.close(fig)
    # ---------------- Hàng 3: mức nguy cơ theo phân khúc + hệ số mô hình ----------------
    a, b = st.columns([3, 2])
    with a, khung():
        st.markdown(tieu_de_khoi_html("Mức nguy cơ trong từng phân khúc RFM", "Cho thấy mô hình và luật RFM nhất quán với nhau đến đâu (%)"), unsafe_allow_html=True)
        pb = phan_bo_nguy_co_theo_nhom(bang)
        fig, ax = plt.subplots(figsize=(7.4, 3.4))
        trai = np.zeros(len(pb))
        for m in MUC:
            ax.barh(pb.index[::-1], pb[m][::-1], left=trai[::-1], color=MAU_NGUY_CO[m], height=0.55, label=TEN_MUC[m])
            for i, (v, l) in enumerate(zip(pb[m][::-1], trai[::-1])):
                if v >= 7:
                    ax.text(l + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=9, color="white", fontweight="bold")
            trai = trai + pb[m].values
        ax.set_xlim(0, 100)
        dinh_dang_bieu_do(ax, "x")
        ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
        st.pyplot(fig)
        plt.close(fig)
    with b, khung(), st.expander("Chi tiết kỹ thuật"):
        st.markdown(tieu_de_khoi_html("Yếu tố ảnh hưởng đến khả năng quay lại", "Hệ số mô hình (âm: giảm xác suất, dương: tăng)"), unsafe_allow_html=True)
        hs = he_so_mo_hinh(kq)[::-1]
        fig, ax = plt.subplots(figsize=(5, 3.4))
        ax.barh(hs.index, hs.values, color=["#10B981" if v > 0 else "#EF4444" for v in hs.values], height=0.5)
        for y, v in enumerate(hs.values):
            ax.text(v, y, f"   {v:+.2f}" if v >= 0 else f"{v:+.2f} ", va="center", ha="left" if v >= 0 else "right", fontsize=9, color="#374151")
        ax.axvline(0, color="#9CA3AF", lw=1)
        gioi_han_x = max(0.7, np.abs(hs.values).max() * 1.35)
        ax.set_xlim(-gioi_han_x, gioi_han_x)
        dinh_dang_bieu_do(ax, "x")
        st.pyplot(fig)
        plt.close(fig)
    # ---------------- Thẻ đọc kết quả ----------------
    c1, c2, c3 = st.columns(3)
    c1.markdown(the_chien_luoc_html("Cách đọc kết quả", "#2563EB",
                ["Mô hình xếp khách theo khả năng quay lại trong 52 ngày; dùng để <b>chọn nhóm ưu tiên</b>, không dự đoán chính xác từng người.",
                 "Đầu vào chỉ gồm R, F, M của khách."]), unsafe_allow_html=True)
    c2.markdown(the_chien_luoc_html("Hành động đề xuất", "#10B981",
                [f"Nhóm quay lại thấp giữ {vn(ts.loc['CAO', 'tong_chi'] / tong_chi * 100, 1)}% tổng chi lịch sử: ưu tiên ưu đãi có hạn dùng cho khách có giá trị lớn.",
                 "Nhóm quay lại cao hơn: giữ nhịp chăm sóc thường xuyên, bán kèm phụ kiện."]), unsafe_allow_html=True)
    c3.markdown(the_chien_luoc_html("Hạn chế cần lưu ý", "#F59E0B",
                [f"ROC-AUC {vn(kq['auc'], 2)}: khả năng phân biệt còn hạn chế.",
                 "Xác suất dùng để xếp hạng, không đọc như xác suất tuyệt đối.",
                 "Danh sách ưu tiên cắt theo % do người dùng chọn theo năng lực chăm sóc, không phải ngưỡng tối ưu."]), unsafe_allow_html=True)
