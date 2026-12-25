"""APP.PY – ghép 4 tab thành ứng dụng web. Chạy:   streamlit run app.py
File này: (1) đặt cấu hình trang, (2) nhúng CSS, (3) đọc dữ liệu, huấn luyện mô hình MỘT lần, tính RFM/luật,
(4) vẽ thanh tiêu đề và ghép 4 tab."""
import os
import streamlit as st
from ham_chung import (MAU_THE, tai_du_lieu, tinh_rfm, tinh_luat, vn, huan_luyen_du_bao,
                       cham_diem_moc_moi, gan_canh_bao)
import tab1_dashboard, tab2_rfm, tab3_mua_kem, tab4_du_bao

st.set_page_config(page_title="Phân tích thiết bị - phụ kiện văn phòng", page_icon="📊", layout="wide")

# CSS: nền sáng, thanh tiêu đề xanh ngọc, thẻ KPI gradient bo góc, khung biểu đồ trắng đổ bóng nhẹ
CSS = """<style>
.stApp { background: #F4F6F9; }
.block-container { padding-top: 1.1rem; padding-bottom: 2rem; max-width: 1500px; }
header[data-testid="stHeader"] { background: transparent; }
h1, h2, h3, p, label, span, div { color: #1F2937; }
/* Thanh tiêu đề */
.thanh-tren { background: linear-gradient(120deg, #0B6E69 0%, #0E8F86 55%, #1D6FD8 100%); border-radius: 16px;
    padding: 18px 26px; margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center;
    box-shadow: 0 8px 22px rgba(14, 143, 134, 0.25); }
.thanh-tren-tieu-de { color: #FFFFFF !important; font-size: 1.45rem; font-weight: 700; letter-spacing: .2px; }
.thanh-tren-phu-de { color: rgba(255,255,255,.85) !important; font-size: .92rem; margin-top: 2px; }
.thanh-tren-the { background: rgba(255,255,255,.18); color: #FFFFFF !important; border-radius: 999px; padding: 7px 16px;
    font-size: .85rem; white-space: nowrap; }
/* Tab dạng viên thuốc */
.stTabs [data-baseweb="tab-list"] { gap: 8px; background: transparent; }
.stTabs [data-baseweb="tab"] { background: #FFFFFF; border-radius: 12px; padding: 9px 20px; height: auto;
    box-shadow: 0 2px 8px rgba(17, 24, 39, .06); font-weight: 600; }
.stTabs [aria-selected="true"] { background: linear-gradient(120deg, #1D6FD8, #0E8F86); }
.stTabs [aria-selected="true"] p, .stTabs [aria-selected="true"] span, .stTabs [aria-selected="true"] div { color: #FFFFFF !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }
/* Thẻ KPI gradient */
.the-kpi { position: relative; overflow: hidden; border-radius: 16px; padding: 16px 18px; min-height: 118px;
    box-shadow: 0 8px 18px rgba(17, 24, 39, .14); margin-bottom: 12px; }
.the-kpi::after { content: ""; position: absolute; right: -28px; top: -28px; width: 110px; height: 110px; border-radius: 50%;
    background: rgba(255,255,255,.18); }
.the-kpi-nhan { color: rgba(255,255,255,.95) !important; font-size: .86rem; font-weight: 600; }
.the-kpi-gia-tri { color: #FFFFFF !important; font-size: 1.55rem; font-weight: 800; margin: 6px 0 4px 0; line-height: 1.15; }
.the-kpi-ghi-chu { color: rgba(255,255,255,.92) !important; font-size: .76rem; line-height: 1.3; }
/* Khung biểu đồ trắng bo góc */
div[data-testid="stVerticalBlockBorderWrapper"] { background: #FFFFFF; border-radius: 16px; border: 1px solid #E8ECF2;
    box-shadow: 0 4px 14px rgba(17, 24, 39, .06); }
.khoi-tieu-de { font-size: 1.02rem; font-weight: 700; color: #111827 !important; margin-bottom: 2px; }
.khoi-phu-de { font-size: .8rem; color: #6B7280 !important; margin-bottom: 6px; }
/* Thẻ chiến lược */
.the-cl { background: #FFFFFF; border-radius: 14px; padding: 14px 16px; box-shadow: 0 4px 14px rgba(17, 24, 39, .07);
    margin-bottom: 12px; min-height: 150px; }
.the-cl-tieu-de { font-weight: 800; font-size: 1rem; margin-bottom: 6px; }
.the-cl-dong { font-size: .82rem; line-height: 1.45; margin-bottom: 5px; color: #374151 !important; }
.the-cl-dong b { color: #111827; }
/* Ô chọn */
div[data-baseweb="select"] > div { border-radius: 10px; background: #FFFFFF; }
/* Nút tải CSV (ví dụ: danh sách ưu tiên ở tab Dự báo rời bỏ) — đặt ở đây để dùng chung toàn app,
   không nhúng lại <style> mỗi lần tab đó render */
.stDownloadButton button { background: #DC2626; border: 0; border-radius: 12px; padding: 12px 28px;
    box-shadow: 0 6px 16px rgba(220,38,38,.35); }
.stDownloadButton button:hover { background: #B91C1C; }
.stDownloadButton button p { color: #FFFFFF !important; font-weight: 700; font-size: 1.02rem; }
</style>"""
CSS = CSS.replace("</style>", "".join(f".kpi-{k} {{ background: linear-gradient(135deg, {a}, {b}); }}"
                                      for k, (a, b) in MAU_THE.items()) + "</style>")
st.markdown(CSS, unsafe_allow_html=True)


# Đọc và tính toán MỘT lần, lưu vào bộ nhớ đệm
@st.cache_data
def nap_du_lieu():
    return tai_du_lieu()                # đọc kz_office_clean.csv


@st.cache_resource
def nap_mo_hinh():
    """Nơi DUY NHẤT huấn luyện mô hình. Trả về (kết quả tại mốc 30/09, bảng chấm điểm tại 21/11)."""
    d = nap_du_lieu()
    kq = huan_luyen_du_bao(d)
    return kq, cham_diem_moc_moi(d, kq)


@st.cache_data
def nap_rfm():
    return gan_canh_bao(tinh_rfm(nap_du_lieu()), nap_mo_hinh()[1])   # bảng nội bộ


@st.cache_data
def nap_luat():
    return tinh_luat(nap_du_lieu(), "user_id")     # luật mua kèm theo nhóm hàng


try:
    df = nap_du_lieu()
    kq_mo_hinh, bang_hien_tai = nap_mo_hinh()
    rfm, luat = nap_rfm(), nap_luat()
except (FileNotFoundError, ValueError) as e:
    st.error(f"Không đọc hoặc xử lý được dữ liệu. {e}")
    st.stop()
except ImportError:
    st.error("Thiếu thư viện scikit-learn. Cài bằng lệnh: pip install scikit-learn")
    st.stop()

# Thanh tiêu đề
st.markdown(
    '<div class="thanh-tren"><div>'
    '<div class="thanh-tren-tieu-de">Phân tích khách hàng thiết bị - phụ kiện công nghệ văn phòng</div>'
    '<div class="thanh-tren-phu-de">Phân khúc RFM · Nhận diện nguy cơ rời bỏ · Gợi ý mua kèm</div></div>'
    f'<div class="thanh-tren-the">Dữ liệu: {vn(len(df))} dòng · {vn(df["order_id"].nunique())} đơn · '
    f'{vn(df["user_id"].nunique())} khách · 05/01 – 21/11/2020{" · DỮ LIỆU GIẢ LẬP" if os.path.exists("DEMO") else ""}</div></div>',
    unsafe_allow_html=True)

# Ghép tab
t1, t2, t3, t4 = st.tabs(["Tổng quan", "Phân khúc RFM", "Gợi ý mua kèm", "Dự báo rời bỏ"])
with t1:
    tab1_dashboard.hien_thi(df, rfm)
with t2:
    tab2_rfm.hien_thi(df, rfm, luat)
with t3:
    tab3_mua_kem.hien_thi(df, luat)
with t4:
    tab4_du_bao.hien_thi(rfm, kq_mo_hinh, bang_hien_tai)
