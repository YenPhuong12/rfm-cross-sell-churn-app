"""TAB 1 – TỔNG QUAN DOANH NGHIỆP (chỉ số tổng hợp, không có thông tin từng khách hàng)."""
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from ham_chung import (tinh_kpi, khoang_cach_mua_lai, xu_huong_theo_thang, co_cau_vai_tro, co_cau_thuong_hieu,
                        tong_hop_nhom_hang, top_san_pham, the_kpi_html, tieu_de_khoi_html, dinh_dang_bieu_do,
                        vn, MAU_VAI_TRO, TEN_VAI_TRO, BANG_MAU)
def khung():
    """Khung trắng bo góc chứa một biểu đồ (dùng st.container có viền, bản Streamlit cũ thì bỏ viền)."""
    try:
        return st.container(border=True)
    except TypeError:
        return st.container()
def hien_bang(bang):
    """Hiển thị bảng full chiều rộng, ẩn cột chỉ số; tương thích nhiều phiên bản Streamlit."""
    try:
        st.dataframe(bang, hide_index=True, width="stretch")
    except Exception:
        st.dataframe(bang, hide_index=True, use_container_width=True)
def hien_thi(df, rfm):
    # ---------------- Bộ lọc ----------------
    c1, c2, c3 = st.columns(3)
    thang = c1.selectbox("Thời gian", ["Tất cả"] + sorted(df["year_month"].unique().tolist()))
    nhom_hang = c2.selectbox("Nhóm hàng", ["Tất cả"] + sorted(df["item_type"].unique().tolist()))
    hang_top = (df[df["brand"] != "unknown"].groupby("brand") ["revenue"].sum()
                    .sort_values(ascending=False).head(20).index.tolist())
    thuong_hieu = c3.selectbox("Thương hiệu", ["Tất cả"] + hang_top)
    du_xu_huong = df                                          # dùng cho biểu đồ xu hướng (luôn đủ các tháng)
    if nhom_hang != "Tất cả":
        du_xu_huong = du_xu_huong[du_xu_huong["item_type"] == nhom_hang]
    if thuong_hieu != "Tất cả":
        du_xu_huong = du_xu_huong[du_xu_huong["brand"] == thuong_hieu]
    du_lieu = du_xu_huong if thang == "Tất cả" else du_xu_huong[du_xu_huong["year_month"] == thang]
    if len(du_lieu) == 0:
        st.warning("Không có dữ liệu cho bộ lọc đã chọn. Hãy chọn lại.")
        return
    # ---------------- Hàng thẻ KPI ----------------
    kpi = tinh_kpi(du_lieu)
    vai_tro = co_cau_vai_tro(du_lieu)
    ty_tb = vai_tro.get("device", 0) / vai_tro.sum() * 100
    chu_ky = khoang_cach_mua_lai(df).median()                 # chu kỳ luôn tính trên toàn bộ dữ liệu
    ty_le_cao = float((rfm["canh_bao"] == "CAO").mean()) * 100
    the = [("Tổng doanh thu", f"{vn(kpi['tong_doanh_thu'] / 1e6, 2)} tr USD", f"Thiết bị chính {vn(ty_tb, 1)}% · Phụ kiện {vn(100 - ty_tb, 1)}%", "cam"),
            ("Số đơn hàng", vn(kpi["so_don"]), f"{vn(kpi['so_khach'])} khách hàng", "tim"),
            ("Giá trị đơn trung bình", f"{vn(kpi['gia_tri_don_tb'])} USD", f"Trung vị: {vn(kpi['gia_tri_don_trung_vi'])} USD", "xanh_la"),
            ("Chu kỳ mua lặp lại", f"{vn(chu_ky)} ngày", "Trung vị giữa hai lần mua (khác ngày)", "xanh_duong"),
            ("Khả năng quay lại thấp", f"{vn(ty_le_cao, 1)}%", "Tỷ lệ trên toàn bộ khách hàng", "hong"),
            ("Tháng bán tốt nhất", xu_huong_theo_thang(du_xu_huong)["doanh_thu"].idxmax()[5:], "Theo doanh thu", "ngoc")]
    for cot, (nhan, gia_tri, ghi_chu, mau) in zip(st.columns(6), the):
        cot.markdown(the_kpi_html(nhan, gia_tri, ghi_chu, mau), unsafe_allow_html=True)
    # ---------------- Hàng 1: xu hướng + cơ cấu vai trò ----------------
    uu = rfm[(rfm["nhom"] == "Có nguy cơ rời bỏ") & (rfm["M"] >= rfm["M"].quantile(0.75))]
    st.info(f"**Việc cần làm:** (1) liên hệ {vn(len(uu))} khách chi tiêu cao có nguy cơ rời bỏ; (2) gợi ý phụ kiện ngay khi khách đặt thiết bị; (3) nhắc khách mới quay lại sau khoảng 2 tuần.")
    a, b = st.columns([2, 1])
    with a, khung():
        st.markdown(tieu_de_khoi_html("Xu hướng doanh thu và số đơn theo tháng", "Vùng xanh: doanh thu (triệu USD) · Đường cam: số đơn"), unsafe_allow_html=True)
        tr = xu_huong_theo_thang(du_xu_huong)
        x = np.arange(len(tr))
        fig, (ax, ax2) = plt.subplots(2, 1, sharex=True, figsize=(8, 3.5))
        ax.fill_between(x, tr["doanh_thu"], color="#93C5FD", alpha=0.45)
        ax.plot(x, tr["doanh_thu"], color="#1D4ED8", lw=2.6, marker="o", ms=5)
        if thang != "Tất cả" and thang in tr.index:
                ax.axvspan(list(tr.index).index(thang) - 0.4, list(tr.index).index(thang) + 0.4, color="#FDE68A", alpha=0.5)
        ax.set_xticks(x)
        ax2.set_xticklabels([m[5:] + ("*" if m.endswith("11") else "") for m in tr.index])
        ax2.set_xlabel("* Tháng (năm 2020; tháng 11 đến 21/11)", fontsize=9, color="#6B7280")
        dinh_dang_bieu_do(ax)
        ax2.set_title("Số đơn", fontsize=9, loc="left")
        ax2.plot(x, tr["so_don"], color="#F59E0B", lw=2, marker="s", ms=4, ls="--")
        ax2.tick_params(colors="#9CA3AF", labelsize=9, length=0)
        for s in ("top", "right", "left", "bottom"):
            ax2.spines[s].set_visible(False)
        ax.legend(handles=[Line2D([0], [0], color="#1D4ED8", lw=2.6, label="Doanh thu (triệu USD)"),
                                Line2D([0], [0], color="#F59E0B", lw=2, ls="--", label="Số đơn")],
                    loc="upper left", frameon=False, fontsize=9)
        st.pyplot(fig)
        plt.close(fig)
    with b, khung():
        st.markdown(tieu_de_khoi_html("Cơ cấu doanh thu theo vai trò", "Thiết bị chính so với phụ kiện"), unsafe_allow_html=True)
        fig, ax = plt.subplots(figsize=(4.2, 3.5))
        nhan = [TEN_VAI_TRO[v] for v in vai_tro.index]
        ax.pie(vai_tro.values, colors=[MAU_VAI_TRO[v] for v in vai_tro.index], startangle=90,
                wedgeprops=dict(width=0.38, edgecolor="white", linewidth=2))
        ax.text(0, 0.06, f"{vn(vai_tro.sum(), 2)}", ha="center", va="center", fontsize=17, fontweight="bold", color="#111827")
        ax.text(0, -0.2, "triệu USD", ha="center", va="center", fontsize=9, color="#6B7280")
        ax.legend(handles=[Patch(color=MAU_VAI_TRO[v], label=f"{TEN_VAI_TRO[v]}    {vn(g / vai_tro.sum() * 100, 1)}%") for v, g in vai_tro.items()],
                    loc="lower center", bbox_to_anchor=(0.5, -0.12), frameon=False, fontsize=9)
        st.pyplot(fig)
        plt.close(fig)
    # ---------------- Hàng 2: thương hiệu + nhóm hàng ----------------
    a, b = st.columns(2)
    with a, khung():
        st.markdown(tieu_de_khoi_html("Cơ cấu doanh thu theo thương hiệu (Top 8)", "Triệu USD, bỏ nhóm chưa rõ hãng"), unsafe_allow_html=True)
        h = co_cau_thuong_hieu(du_lieu, 8)[::-1]
        if len(h) == 0:
                st.info("Không có thương hiệu để hiển thị trong bộ lọc này.")
        else:
                fig, ax = plt.subplots(figsize=(6, 3.5))
                mau = plt.cm.Blues(np.linspace(0.45, 0.95, len(h)))
                ax.barh(h.index, h.values, color=mau, height=0.62)
                for y, v in enumerate(h.values):
                    ax.text(v, y, f"   {vn(v, 2)}", va="center", fontsize=9, color="#374151")
                ax.set_xlim(0, h.values.max() * 1.18)
                dinh_dang_bieu_do(ax, "x")
                st.pyplot(fig)
                plt.close(fig)
    t = tong_hop_nhom_hang(du_lieu)
    with b, khung():
        st.markdown(tieu_de_khoi_html("Cơ cấu số lượng theo nhóm hàng (Top 8)", "Xanh: thiết bị chính · Cam: phụ kiện"), unsafe_allow_html=True)
        q = t.sort_values("so_luong", ascending=False).head(8) [::-1]
        fig, ax = plt.subplots(figsize=(6, 3.5))
        ax.barh(q["item_type"], q["so_luong"], color=[MAU_VAI_TRO[v] for v in q["role"]], height=0.62)
        for y, v in enumerate(q["so_luong"]):
                ax.text(v, y, f"   {vn(v)}", va="center", fontsize=9, color="#374151")
        ax.set_xlim(0, q["so_luong"].max() * 1.18)
        dinh_dang_bieu_do(ax, "x")
        st.pyplot(fig)
        plt.close(fig)
    # ---------------- Hàng 3: so sánh hiệu quả danh mục + bảng ----------------
    a, b = st.columns([3, 2])
    with a, khung():
        st.markdown(tieu_de_khoi_html("So sánh hiệu quả theo danh mục", "Tỷ trọng doanh thu so với tỷ trọng số lượng (%): cột doanh thu dài hơn nghĩa là mặt hàng giá trị cao"), unsafe_allow_html=True)
        k = t.head(8)[::-1].reset_index(drop=True)
        y = np.arange(len(k))
        fig, ax = plt.subplots(figsize=(7, 3.8))
        ax.barh(y + 0.19, k["ty_trong_doanh_thu"], height=0.36, color="#1D4ED8", label="% doanh thu")
        ax.barh(y - 0.19, k["ty_trong_so_luong"], height=0.36, color="#38BDF8", label="% số lượng")
        ax.set_yticks(y)
        ax.set_yticklabels(k["item_type"])
        dinh_dang_bieu_do(ax, "x")
        ax.legend(frameon=False, fontsize=9, loc="lower right")
        st.pyplot(fig)
        plt.close(fig)
    with b, khung():
        st.markdown(tieu_de_khoi_html("Bảng tổng hợp nhóm hàng", "Sắp xếp theo doanh thu"), unsafe_allow_html=True)
        bang = t.head(6).copy()
        bang["Vai trò"] = bang["role"].map(TEN_VAI_TRO)
        bang = bang.rename(columns={"item_type": "Nhóm hàng", "so_luong": "Số lượng", "gia_tb": "Giá TB (USD)", "ty_trong_doanh_thu": "% doanh thu"})
        bang["Giá TB (USD)"] = bang["Giá TB (USD)"].round(0).astype(int)
        bang["% doanh thu"] = bang["% doanh thu"].round(1)
        hien_bang(bang[["Nhóm hàng", "Vai trò", "Số lượng", "Giá TB (USD)", "% doanh thu"]])
        st.markdown(tieu_de_khoi_html("Top 5 sản phẩm bán chạy", "Theo mã sản phẩm"), unsafe_allow_html=True)
        sp = top_san_pham(du_lieu, 5).rename(columns={"product_id": "Mã sản phẩm", "brand": "Hãng", "item_type": "Nhóm hàng", "so_luong": "Số lượng", "doanh_thu": "Doanh thu (USD)"})
        sp["Doanh thu (USD)"] = sp["Doanh thu (USD)"].round(0).astype(int)
        sp["Mã sản phẩm"] = sp["Hãng"] + " " + sp["Nhóm hàng"] + " #" + sp["Mã sản phẩm"].str[-4:]
        sp["Doanh thu (USD)"] = sp["Doanh thu (USD)"].map(vn)
        hien_bang(sp.rename(columns={"Mã sản phẩm": "Sản phẩm"}))


