"""HAM_CHUNG.PY – các hàm dùng chung cho toàn bộ ứng dụng. Gồm: đọc dữ liệu, KPI, RFM, gợi ý mua kèm, dự báo,
các hàm TỔNG HỢP cấp doanh nghiệp (không lộ user_id) và vài hàm giao diện dùng chung. File này KHÔNG import streamlit."""
import pandas as pd
import numpy as np

NGAY_THAM_CHIEU = pd.Timestamp("2020-11-22")      # sau ngày cuối của dữ liệu (21/11/2020)
COT_BAT_BUOC = ["order_id", "user_id", "product_id", "order_time", "order_date", "year_month",
                "revenue", "quantity", "brand", "item_type", "role"]


def tai_du_lieu(duong_dan="kz_office_clean.csv"):
    """Đọc file dữ liệu sạch. ID phải đọc dạng chuỗi (str) để không bị làm tròn.
    Lỗi thiếu file, thiếu cột hoặc sai kiểu được báo bằng thông điệp dễ hiểu."""
    try:
        cot_co = pd.read_csv(duong_dan, nrows=0).columns
    except FileNotFoundError:
        raise FileNotFoundError(f"Không tìm thấy file '{duong_dan}'. Hãy đặt file vào thư mục đang chạy ứng dụng.")
    except pd.errors.EmptyDataError:
        raise ValueError(f"File '{duong_dan}' đang trống.")
    thieu = [c for c in COT_BAT_BUOC if c not in cot_co]
    if thieu:
        raise ValueError(f"File '{duong_dan}' thiếu cột: {', '.join(thieu)}.")
    df = pd.read_csv(duong_dan, dtype={"order_id": str, "user_id": str, "product_id": str, "year_month": str})
    if df.empty:
        raise ValueError(f"File '{duong_dan}' không có dòng dữ liệu nào.")
    for cot in ["order_time", "order_date"]:
        try:
            df[cot] = pd.to_datetime(df[cot])
        except (ValueError, TypeError):
            raise ValueError(f"Cột '{cot}' có giá trị không đọc được thành ngày giờ.")
    for cot in ["revenue", "quantity"]:
        if not pd.api.types.is_numeric_dtype(df[cot]):
            raise ValueError(f"Cột '{cot}' phải là số.")
    return df


# ======================= TÍNH NĂNG 1: DASHBOARD =======================
def tinh_don_hang(du_lieu):
    """Gộp các dòng sản phẩm thành bảng mỗi dòng = 1 đơn hàng."""
    return du_lieu.groupby("order_id").agg(
        user_id=("user_id", "first"),
        order_date=("order_date", "first"),
        gia_tri=("revenue", "sum"),
    ).reset_index()


def tinh_kpi(du_lieu):
    """Các chỉ số tổng quan cho Dashboard."""
    don = tinh_don_hang(du_lieu)
    return {
        "tong_doanh_thu": du_lieu["revenue"].sum(),
        "so_don": len(don),
        "so_khach": du_lieu["user_id"].nunique(),
        "gia_tri_don_tb": don["gia_tri"].mean(),
        "gia_tri_don_trung_vi": don["gia_tri"].median(),
    }


def khoang_cach_mua_lai(du_lieu):
    """Số ngày giữa hai đơn liên tiếp của cùng một khách (chỉ tính các đơn khác ngày)."""
    don = tinh_don_hang(du_lieu).sort_values(["user_id", "order_date"])
    don["khoang_cach"] = don.groupby("user_id")["order_date"].diff().dt.days
    kc = don["khoang_cach"].dropna()
    return kc[kc > 0]


# ======================= TÍNH NĂNG 2: RFM =======================
GOI_Y_CHAM_SOC = {
    "VIP": "Chăm sóc riêng: ưu đãi độc quyền, người phụ trách riêng, mời dùng thử sản phẩm mới.",
    "Trung thành": "Ưu đãi riêng, tích điểm, mời dùng thử sản phẩm mới của hãng họ hay mua.",
    "Tiềm năng": "Gợi ý phụ kiện hợp với thiết bị vừa mua và nhắc mua lại sau khoảng 2 tuần.",
    "Có nguy cơ rời bỏ": "Gửi mã giảm giá có hạn dùng, ưu tiên phụ kiện hợp với thiết bị đã mua.",
    "Lâu chưa quay lại": "Chiến dịch kéo khách quay lại (win-back): ưu đãi mạnh hơn, chi phí thấp.",
}
THU_TU_NHOM = ["Có nguy cơ rời bỏ", "Tiềm năng", "Trung thành", "Lâu chưa quay lại"]


def tinh_rfm(du_lieu, ngay_tham_chieu=NGAY_THAM_CHIEU):
    """Tính R, F, M cho từng khách, chấm điểm 1-5 và chia nhóm.
    Cột canh_bao KHÔNG tính ở đây: nguồn duy nhất là mô hình dự báo (xem gan_canh_bao)."""
    u = du_lieu.groupby("user_id").agg(
        lan_mua_cuoi=("order_date", "max"),
        F=("order_id", "nunique"),            # Frequency: số đơn hàng
        M=("revenue", "sum"),                 # Monetary: tổng tiền đã chi
    )
    u["R"] = (ngay_tham_chieu - u["lan_mua_cuoi"]).dt.days     # Recency: số ngày chưa quay lại
    # Chấm điểm 1-5 (5 là tốt nhất); rank(method="first") giúp chia đều dù có nhiều giá trị trùng nhau
    u["R_diem"] = pd.qcut(u["R"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    u["M_diem"] = pd.qcut(u["M"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    # F: phần lớn khách chỉ mua 1 đơn nên chia ngưỡng thủ công
    u["F_diem"] = pd.cut(u["F"], [0, 1, 2, 3, 5, np.inf], labels=[1, 2, 3, 4, 5]).astype(int)
    # Chia 4 nhóm theo luật (ngưỡng 90 và 180 ngày)
    dieu_kien = [u["R"] > 180, u["R"] > 90, u["F"] >= 3]
    ten_nhom = ["Lâu chưa quay lại", "Có nguy cơ rời bỏ", "Trung thành"]
    u["nhom"] = np.select(dieu_kien, ten_nhom, default="Tiềm năng")
    # Nhãn con VIP: Trung thành, điểm R từ 4 và điểm M = 5
    u["nhom_chi_tiet"] = np.where((u["nhom"] == "Trung thành") & (u["R_diem"] >= 4) & (u["M_diem"] == 5),
                                  "VIP", u["nhom"])
    u["goi_y_cham_soc"] = u["nhom_chi_tiet"].map(GOI_Y_CHAM_SOC)
    return u


def kiem_chung_nhom(du_lieu, ngay_cat="2020-09-30"):
    """Kiểm chứng: tính RFM tại ngày cắt, rồi xem nhóm nào quay lại mua sau đó."""
    ngay_cat = pd.Timestamp(ngay_cat)
    qua_khu = du_lieu[du_lieu["order_date"] <= ngay_cat]
    tuong_lai = du_lieu[du_lieu["order_date"] > ngay_cat]
    u = tinh_rfm(qua_khu, ngay_cat + pd.Timedelta(days=1))
    u["quay_lai"] = u.index.isin(tuong_lai["user_id"].unique())
    return u


# ======================= TÍNH NĂNG 3: GỢI Ý MUA KÈM (theo nhóm hàng) =======================
def tinh_luat(du_lieu, khoa="order_id", so_chung_toi_thieu=20):
    """Tính support, confidence, lift cho từng cặp loại hàng.
    khoa = "order_id": mua cùng một đơn;   khoa = "user_id": mua trong lịch sử của cùng một khách."""
    gio = du_lieu.drop_duplicates([khoa, "item_type"])[[khoa, "item_type", "role"]]
    vai_tro = gio.drop_duplicates("item_type").set_index("item_type")["role"]
    tong = gio[khoa].nunique()
    so_gio_co = gio.groupby("item_type")[khoa].nunique()
    cap = gio[[khoa, "item_type"]].merge(gio[[khoa, "item_type"]], on=khoa, suffixes=("_a", "_b"))
    cap = cap[cap["item_type_a"] != cap["item_type_b"]]
    luat = cap.groupby(["item_type_a", "item_type_b"]).size().reset_index(name="so_chung")
    luat["support"] = luat["so_chung"] / tong
    luat["confidence"] = luat["so_chung"] / luat["item_type_a"].map(so_gio_co)
    luat["lift"] = luat["confidence"] / (luat["item_type_b"].map(so_gio_co) / tong)
    luat["vai_tro_a"] = luat["item_type_a"].map(vai_tro)
    luat["vai_tro_b"] = luat["item_type_b"].map(vai_tro)
    luat = luat[luat["so_chung"] >= so_chung_toi_thieu].copy()
    luat["lift"] = luat["lift"].round(2)
    return luat.sort_values("confidence", ascending=False).reset_index(drop=True)


def nhan_lift(lift):
    """Diễn giải lift: lift > 1 nghĩa là hai món được mua cùng nhau nhiều hơn mức ngẫu nhiên."""
    if lift >= 1.5:
        return "Liên quan mạnh"
    if lift >= 1:
        return "Liên quan nhẹ"
    return "Chỉ phổ biến (không liên quan hơn mức thường)"


def goi_y(luat, loai_hang, n=5):
    """Top n phụ kiện thường được mua kèm với một loại hàng (xếp theo confidence)."""
    kq = luat[(luat["item_type_a"] == loai_hang) & (luat["vai_tro_b"] == "accessory")]
    kq = kq.sort_values("confidence", ascending=False).head(n)
    kq = kq[["item_type_b", "so_chung", "confidence", "lift"]].rename(columns={"item_type_b": "phu_kien_goi_y"})
    kq["danh_gia"] = kq["lift"].apply(nhan_lift)
    return kq


def danh_gia_hit_rate(du_lieu, ngay_cat="2020-09-30"):
    """Đánh giá gợi ý phụ kiện theo thời gian: học luật từ dữ liệu ĐẾN ngày cắt, rồi xem khách có mua
    loại phụ kiện MỚI SAU ngày cắt hay không. hit@k = tỷ lệ khách có ít nhất 1 gợi ý trúng."""
    ngay_cat = pd.Timestamp(ngay_cat)
    qua_khu = du_lieu[du_lieu["order_date"] <= ngay_cat]
    tuong_lai = du_lieu[du_lieu["order_date"] > ngay_cat]
    luat = tinh_luat(qua_khu, "user_id", so_chung_toi_thieu=10)
    da_mua = qua_khu.groupby("user_id")["item_type"].agg(set)
    mua_moi = tuong_lai[tuong_lai["role"] == "accessory"].groupby("user_id")["item_type"].agg(set)
    khach = [u for u in da_mua.index if u in mua_moi.index and (mua_moi[u] - da_mua[u])]
    pho_bien = (qua_khu[qua_khu["role"] == "accessory"].groupby("item_type")["user_id"].nunique()
                .sort_values(ascending=False))

    def goi_y_pho_bien(u):
        return [t for t in pho_bien.index if t not in da_mua[u]]

    def goi_y_luat(u, chi_lift_cao=False):
        r = luat[luat["item_type_a"].isin(da_mua[u]) & (luat["vai_tro_b"] == "accessory")
                 & ~luat["item_type_b"].isin(da_mua[u])]
        cot = "confidence"
        if chi_lift_cao:
            r, cot = r[r["lift"] > 1], "lift"
        ds = list(r.groupby("item_type_b")[cot].max().sort_values(ascending=False).index)
        return ds + [t for t in goi_y_pho_bien(u) if t not in ds]      # bổ sung bằng món phổ biến

    cach = {"Phổ biến nhất": goi_y_pho_bien,
            "Luật mua kèm (confidence)": goi_y_luat,
            "Luật mua kèm (lift > 1)": lambda u: goi_y_luat(u, True)}
    dong = []
    for ten, ham in cach.items():
        hang = {}
        for k in (1, 3):
            trung = sum(len(set(ham(u)[:k]) & (mua_moi[u] - da_mua[u])) > 0 for u in khach)
            hang[f"hit@{k}"] = trung / max(len(khach), 1)
        dong.append({"cach_goi_y": ten, **hang})
    kq = pd.DataFrame(dong).set_index("cach_goi_y")
    kq.attrs["so_khach_danh_gia"] = len(khach)
    return kq


# ======================= TÍNH NĂNG 4: DỰ BÁO NGUY CƠ RỜI BỎ =======================
def huan_luyen_du_bao(du_lieu, ngay_cat="2020-09-30", so_ngay=52, ty_le_test=0.3, seed=42):
    """Dự báo xác suất khách QUAY LẠI mua trong `so_ngay` ngày sau `ngay_cat`.
    Xác suất càng thấp thì nguy cơ rời bỏ càng cao. Đầu vào: R, F, M (lấy logarit)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import roc_auc_score, roc_curve
    ngay_cat = pd.Timestamp(ngay_cat)
    bang = tinh_rfm(du_lieu[du_lieu["order_date"] <= ngay_cat], ngay_cat)
    sau = du_lieu[(du_lieu["order_date"] > ngay_cat) &
                  (du_lieu["order_date"] <= ngay_cat + pd.Timedelta(days=so_ngay))]
    bang["quay_lai"] = bang.index.isin(sau["user_id"].unique()).astype(int)
    X = np.log1p(bang[["R", "F", "M"]])
    X_tr, X_te, y_tr, y_te = train_test_split(X, bang["quay_lai"], test_size=ty_le_test,
                                              random_state=seed, stratify=bang["quay_lai"])
    chuan_hoa = StandardScaler().fit(X_tr)
    mo_hinh = LogisticRegression(max_iter=1000).fit(chuan_hoa.transform(X_tr), y_tr)
    bang["p_quay_lai"] = mo_hinh.predict_proba(chuan_hoa.transform(X))[:, 1]
    p_te = bang.loc[X_te.index, "p_quay_lai"]
    auc = roc_auc_score(y_te, p_te)
    fpr, tpr, _ = roc_curve(y_te, p_te)
    # Chia 2 mức bằng nhau theo xác suất (nửa thấp hơn = nguy cơ CAO)
    bang["muc_nguy_co"] = pd.qcut(bang["p_quay_lai"].rank(method="first"), 2, labels=["CAO", "THẤP"]).astype(str)
    bang["diem_uu_tien"] = (1 - bang["p_quay_lai"]) * bang["M"]       # nguy cơ rời bỏ × tổng chi
    bang["tap"] = np.where(bang.index.isin(X_te.index), "kiem_tra", "huan_luyen")
    return {"bang": bang, "mo_hinh": mo_hinh, "chuan_hoa": chuan_hoa, "auc": auc,
            "fpr": fpr, "tpr": tpr, "ngay_cat": ngay_cat, "so_ngay": so_ngay}


def cham_diem_moc_moi(du_lieu, ket_qua, ngay="2020-11-21"):
    """Dùng mô hình đã huấn luyện để chấm điểm khách tại một ngày mới (chưa biết kết quả tương lai)."""
    ngay = pd.Timestamp(ngay)
    bang = tinh_rfm(du_lieu[du_lieu["order_date"] <= ngay], ngay)
    X = np.log1p(bang[["R", "F", "M"]])
    bang["p_quay_lai"] = ket_qua["mo_hinh"].predict_proba(ket_qua["chuan_hoa"].transform(X))[:, 1]
    # dùng cùng ngưỡng xác suất của mốc kiểm chứng để mức nguy cơ so sánh được giữa hai mốc
    p_ref = ket_qua["bang"]["p_quay_lai"]
    bang["muc_nguy_co"] = np.where(bang["p_quay_lai"] <= p_ref.median(), "CAO", "THẤP")
    bang["diem_uu_tien"] = (1 - bang["p_quay_lai"]) * bang["M"]
    return bang


def gan_canh_bao(rfm, bang_du_bao):
    """NGUỒN DUY NHẤT của cột canh_bao: mức nguy cơ do mô hình dự báo."""
    r = rfm.copy()
    muc = bang_du_bao["muc_nguy_co"].reindex(r.index)
    r["canh_bao"] = np.where(muc == "CAO", "CAO", "Không")
    return r


def danh_sach_nguy_co_cao(bang_du_bao, rfm, ty_le_top=0.1):
    """Lọc khách muc_nguy_co == "CAO", xếp giảm dần theo diem_uu_tien, giữ top ty_le_top (0.1 = 10%)."""
    cao = bang_du_bao[bang_du_bao["muc_nguy_co"] == "CAO"].sort_values("diem_uu_tien", ascending=False)
    cao = cao.head(int(np.ceil(len(cao) * ty_le_top)))
    ds = rfm.loc[cao.index, ["nhom_chi_tiet", "R", "F", "M"]].copy()
    ds["xac_suat_roi_bo"] = (1 - cao["p_quay_lai"]).round(4)
    ds["diem_uu_tien"] = cao["diem_uu_tien"].round(2)
    ds["hanh_dong"] = rfm.loc[cao.index, "goi_y_cham_soc"]
    return ds.rename_axis("user_id").reset_index()


# =================================================================
# TỔNG HỢP CẤP DOANH NGHIỆP (chỉ trả về số liệu gộp, KHÔNG có user_id)
# =================================================================
def xu_huong_theo_thang(du_lieu):
    """Doanh thu (triệu USD) và số đơn theo từng tháng."""
    g = du_lieu.groupby("year_month").agg(doanh_thu=("revenue", "sum"), so_don=("order_id", "nunique"))
    g["doanh_thu"] = g["doanh_thu"] / 1e6
    return g


def co_cau_vai_tro(du_lieu):
    """Doanh thu (triệu USD) của thiết bị chính (device) và phụ kiện (accessory)."""
    return du_lieu.groupby("role")["revenue"].sum() / 1e6


def co_cau_thuong_hieu(du_lieu, top_n=8):
    """Top thương hiệu theo doanh thu (triệu USD), bỏ nhóm unknown."""
    h = du_lieu[du_lieu["brand"] != "unknown"].groupby("brand")["revenue"].sum().sort_values(ascending=False)
    return h.head(top_n) / 1e6


def tong_hop_nhom_hang(du_lieu):
    """Bảng tóm tắt theo nhóm hàng: số lượng, doanh thu, giá trung bình, tỷ trọng."""
    t = du_lieu.groupby(["item_type", "role"]).agg(so_luong=("quantity", "sum"), doanh_thu=("revenue", "sum")).reset_index()
    t["gia_tb"] = t["doanh_thu"] / t["so_luong"]
    t["ty_trong_so_luong"] = t["so_luong"] / t["so_luong"].sum() * 100
    t["ty_trong_doanh_thu"] = t["doanh_thu"] / t["doanh_thu"].sum() * 100
    return t.sort_values("doanh_thu", ascending=False).reset_index(drop=True)


def top_san_pham(du_lieu, n=5):
    """Top sản phẩm bán chạy (theo mã sản phẩm, không liên quan đến khách hàng)."""
    return (du_lieu.groupby(["product_id", "brand", "item_type"])
            .agg(so_luong=("quantity", "sum"), doanh_thu=("revenue", "sum"))
            .sort_values("so_luong", ascending=False).head(n).reset_index())


def tom_tat_phan_khuc(rfm):
    """Mỗi nhóm RFM: số khách, tỷ trọng khách, doanh thu, tỷ trọng doanh thu, R/F/M trung bình."""
    g = rfm.groupby("nhom").agg(so_khach=("F", "size"), doanh_thu=("M", "sum"),
                                R_tb=("R", "mean"), F_tb=("F", "mean"), M_tb=("M", "mean"))
    g["ty_trong_khach"] = g["so_khach"] / g["so_khach"].sum() * 100
    g["ty_trong_doanh_thu"] = g["doanh_thu"] / g["doanh_thu"].sum() * 100
    return g.reindex(THU_TU_NHOM)


def phan_bo_canh_bao(rfm):
    """Số khách theo (nhóm RFM × mức cảnh báo)."""
    t = pd.crosstab(rfm["nhom"], rfm["canh_bao"])
    return t.reindex(index=THU_TU_NHOM, columns=["CAO", "Không"]).fillna(0).astype(int)


def tom_tat_canh_bao(rfm):
    """Tỷ lệ khách cảnh báo CAO và phần tổng chi mà họ chiếm."""
    cao = rfm["canh_bao"] == "CAO"
    return {"so_khach_cao": int(cao.sum()), "ty_le_khach_cao": float(cao.mean()),
            "ty_trong_chi_cao": float(rfm.loc[cao, "M"].sum() / rfm["M"].sum())}


def ty_le_quay_lai_theo_nhom(du_lieu, ngay_cat="2020-09-30"):
    """Kiểm chứng: tỷ lệ khách thật sự quay lại sau ngày cắt, theo nhóm RFM; kèm tỷ lệ chung."""
    b = kiem_chung_nhom(du_lieu, ngay_cat)
    return b.groupby("nhom")["quay_lai"].mean().reindex(THU_TU_NHOM), float(b["quay_lai"].mean())


def ma_tran_mua_kem(luat, chi_so="confidence"):
    """Ma trận thiết bị chính (hàng) × phụ kiện (cột) cho một chỉ số (confidence hoặc lift)."""
    r = luat[(luat["vai_tro_a"] == "device") & (luat["vai_tro_b"] == "accessory")]
    return r.pivot(index="item_type_a", columns="item_type_b", values=chi_so).fillna(0)


def combo_manh_nhat(luat, n=6, so_chung_toi_thieu=30):
    """Các cặp thiết bị → phụ kiện có lift cao nhất (n=None: lấy tất cả cặp đủ điều kiện)."""
    r = luat[(luat["vai_tro_a"] == "device") & (luat["vai_tro_b"] == "accessory") & (luat["so_chung"] >= so_chung_toi_thieu)]
    r = r.sort_values("lift", ascending=False).reset_index(drop=True)
    return r if n is None else r.head(n)


def cap_thuong_hieu_mua_kem(du_lieu, n=8):
    """Cặp (thương hiệu thiết bị, thương hiệu phụ kiện) xuất hiện cùng trong một đơn nhiều nhất."""
    ok = du_lieu[du_lieu["brand"] != "unknown"]
    tb = ok[ok["role"] == "device"][["order_id", "brand"]].drop_duplicates()
    pk = ok[ok["role"] == "accessory"][["order_id", "brand"]].drop_duplicates()
    cap = tb.merge(pk, on="order_id", suffixes=("_tb", "_pk"))
    kq = cap.groupby(["brand_tb", "brand_pk"]).size().reset_index(name="so_cap")
    return kq.sort_values("so_cap", ascending=False).head(n).reset_index(drop=True)


def chien_luoc_theo_nhom(du_lieu, rfm, luat, ty_le_toi_thieu=0.03):
    """Với mỗi nhóm RFM: (1) loại thiết bị nhiều khách của nhóm từng mua nhất;
    (2) combo có lift cao nhất trong số các thiết bị mà ít nhất 3% khách của nhóm từng mua."""
    tb = du_lieu[du_lieu["role"] == "device"][["user_id", "item_type"]].drop_duplicates()
    tb["nhom"] = tb["user_id"].map(rfm["nhom"])
    luat_manh = luat[(luat["vai_tro_a"] == "device") & (luat["vai_tro_b"] == "accessory")
                     & (luat["so_chung"] >= 30) & (luat["lift"] > 1)]
    kq = {}
    for nhom in THU_TU_NHOM:
        so_khach = int((rfm["nhom"] == nhom).sum())
        ty_le = tb[tb["nhom"] == nhom].groupby("item_type")["user_id"].nunique() / max(so_khach, 1)
        if len(ty_le) == 0:
            continue
        pho_bien = ty_le.sort_values(ascending=False)
        ung_vien = luat_manh[luat_manh["item_type_a"].isin(ty_le[ty_le >= ty_le_toi_thieu].index)]
        ung_vien = ung_vien.sort_values("lift", ascending=False)
        muc = {"thiet_bi": pho_bien.index[0], "ty_le": float(pho_bien.iloc[0]),
               "combo_tb": None, "combo_pk": None, "combo_lift": None, "combo_ty_le": None}
        if len(ung_vien):
            c = ung_vien.iloc[0]
            muc.update({"combo_tb": c["item_type_a"], "combo_pk": c["item_type_b"],
                        "combo_lift": float(c["lift"]), "combo_ty_le": float(ty_le[c["item_type_a"]])})
        kq[nhom] = muc
    return kq


def tom_tat_nguy_co(bang):
    """Theo mức nguy cơ: số khách, tổng chi lịch sử (triệu USD) và (nếu có) tỷ lệ quay lại thật."""
    g = bang.groupby("muc_nguy_co").agg(so_khach=("M", "size"), tong_chi=("M", "sum"))
    g["tong_chi"] = g["tong_chi"] / 1e6
    if "quay_lai" in bang.columns:
        g["ty_le_quay_lai"] = bang.groupby("muc_nguy_co")["quay_lai"].mean()
    return g.reindex(["THẤP", "CAO"])


def phan_bo_nguy_co_theo_nhom(bang):
    """Tỷ lệ (%) khách ở từng mức nguy cơ bên trong mỗi nhóm RFM."""
    t = pd.crosstab(bang["nhom"], bang["muc_nguy_co"], normalize="index") * 100
    return t.reindex(index=THU_TU_NHOM, columns=["THẤP", "CAO"]).fillna(0)


def he_so_mo_hinh(ket_qua):
    """Hệ số của mô hình logistic (đã chuẩn hóa) cho log(R), log(F), log(M)."""
    return pd.Series(ket_qua["mo_hinh"].coef_[0], index=["R (lâu chưa mua)", "F (số đơn)", "M (tổng chi)"])


# =================================================================
# HÀM GIAO DIỆN DÙNG CHUNG (bảng màu, định dạng số, thẻ HTML) – không cần streamlit
# =================================================================
MAU_THE = {"cam": ("#FFA37A", "#FF6B5B"), "tim": ("#B197FC", "#7C5CFC"), "xanh_la": ("#A9DB63", "#5FB236"),
           "xanh_duong": ("#5BC8FA", "#2563EB"), "hong": ("#FF8DB8", "#F43F5E"), "ngoc": ("#3CDDC8", "#0E9F8E")}
MAU_NHOM = {"Trung thành": "#16A34A", "Tiềm năng": "#2563EB", "Có nguy cơ rời bỏ": "#F59E0B", "Lâu chưa quay lại": "#EF4444"}
MAU_CANH_BAO = {"CAO": "#EF4444", "Không": "#10B981"}
MAU_NGUY_CO = {"THẤP": "#10B981", "CAO": "#EF4444"}
MAU_VAI_TRO = {"device": "#2563EB", "accessory": "#F59E0B"}
TEN_VAI_TRO = {"device": "Thiết bị chính", "accessory": "Phụ kiện"}
BANG_MAU = ["#1D4ED8", "#38BDF8", "#F59E0B", "#10B981", "#EF4444", "#8B5CF6", "#EC4899", "#14B8A6"]


def vn(x, so_le=0):
    """Định dạng số kiểu Việt Nam: dấu chấm ngăn nghìn, dấu phẩy thập phân."""
    s = f"{x:,.{so_le}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def the_kpi_html(nhan, gia_tri, ghi_chu, mau):
    """Thẻ KPI có gradient. CSS của lớp 'the-kpi' nằm trong app.py. Không thụt đầu dòng để Markdown không hiểu nhầm là code."""
    return (f'<div class="the-kpi kpi-{mau}">'
            f'<div class="the-kpi-nhan">{nhan}</div><div class="the-kpi-gia-tri">{gia_tri}</div>'
            f'<div class="the-kpi-ghi-chu">{ghi_chu}</div></div>')


def tieu_de_khoi_html(tieu_de, phu_de=""):
    """Tiêu đề nhỏ phía trên mỗi biểu đồ/khối."""
    p = f'<div class="khoi-phu-de">{phu_de}</div>' if phu_de else ""
    return f'<div class="khoi-tieu-de">{tieu_de}</div>{p}'


def the_chien_luoc_html(tieu_de, mau_vien, dong):
    """Thẻ chiến lược gọn: tiêu đề + vài dòng (mỗi dòng là một chuỗi HTML ngắn)."""
    noi_dung = "".join(f'<div class="the-cl-dong">{d}</div>' for d in dong)
    return (f'<div class="the-cl" style="border-top:4px solid {mau_vien};">'
            f'<div class="the-cl-tieu-de" style="color: {mau_vien};">{tieu_de}</div>{noi_dung}</div>')


def dinh_dang_bieu_do(ax, luoi="y"):
    """Làm gọn biểu đồ matplotlib: bỏ khung thừa, lưới nhạt, chữ xám."""
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#E5E7EB")
    ax.tick_params(colors="#6B7280", labelsize=9, length=0)
    ax.set_axisbelow(True)
    if luoi:
        ax.grid(axis=luoi, color="#EDF0F4", linewidth=1)
