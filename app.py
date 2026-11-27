import io
import threading
from datetime import datetime

import pandas as pd
import streamlit as st

st.set_page_config(page_title="班級飲料團購", page_icon="🧋", layout="wide")

# ---- 菜單（可自行修改品項與價格）----
MENU = {
    "紅茶": 30,
    "綠茶": 30,
    "四季春": 30,
    "檸檬綠": 50,
    "奶茶": 45,
    "珍珠奶茶": 55,
    "鮮奶茶": 60,
    "鮮奶綠": 60,
}
SWEET = ["無糖", "微糖", "半糖", "少糖", "全糖"]
ICE = ["去冰", "微冰", "少冰", "正常冰", "熱"]


# ---- 所有使用者共用的訂單資料（同一個 App 程序內共享）----
@st.cache_resource
def get_store():
    return {"orders": [], "lock": threading.Lock(), "next_id": 1}


store = get_store()


def add_order(name, drink, sweet, ice, qty, note):
    with store["lock"]:
        store["orders"].append(
            {
                "編號": store["next_id"],
                "時間": datetime.now().strftime("%m/%d %H:%M"),
                "姓名": name,
                "飲料": drink,
                "甜度": sweet,
                "冰塊": ice,
                "杯數": qty,
                "單價": MENU[drink],
                "金額": MENU[drink] * qty,
                "備註": note,
            }
        )
        store["next_id"] += 1


def delete_orders(ids):
    with store["lock"]:
        store["orders"] = [o for o in store["orders"] if o["編號"] not in ids]


st.title("🧋 班級飲料團購統計")

left, right = st.columns([1, 2], gap="large")

# ---- 登記訂單 ----
with left:
    st.subheader("登記訂單")
    with st.form("order_form", clear_on_submit=True):
        name = st.text_input("姓名")
        drink = st.selectbox("飲料", list(MENU.keys()), format_func=lambda d: f"{d}（${MENU[d]}）")
        c1, c2 = st.columns(2)
        sweet = c1.selectbox("甜度", SWEET, index=2)
        ice = c2.selectbox("冰塊", ICE, index=2)
        qty = st.number_input("杯數", min_value=1, max_value=20, value=1, step=1)
        note = st.text_input("備註（選填）", placeholder="例如：加珍珠、不要吸管")
        if st.form_submit_button("送出訂單", use_container_width=True):
            if not name.strip():
                st.error("請輸入姓名")
            else:
                add_order(name.strip(), drink, sweet, ice, int(qty), note.strip())
                st.success(f"已登記：{name.strip()} 的 {qty} 杯{drink}")

# ---- 統計 ----
with right:
    orders = list(store["orders"])
    df = pd.DataFrame(orders)

    st.subheader("統計")
    total_cups = int(df["杯數"].sum()) if not df.empty else 0
    total_amount = int(df["金額"].sum()) if not df.empty else 0
    m1, m2, m3 = st.columns(3)
    m1.metric("總杯數", f"{total_cups} 杯")
    m2.metric("總金額", f"${total_amount}")
    m3.metric("訂購人數", df["姓名"].nunique() if not df.empty else 0)

    if df.empty:
        st.info("目前還沒有訂單，先從左邊登記第一筆吧！")
    else:
        tab1, tab2, tab3 = st.tabs(["訂單明細", "依飲料統計", "依人收款"])

        with tab1:
            st.dataframe(df, use_container_width=True, hide_index=True)
            with st.expander("刪除訂單"):
                ids = st.multiselect(
                    "選擇要刪除的訂單",
                    options=df["編號"].tolist(),
                    format_func=lambda i: "#{} {} - {}".format(
                        i,
                        df.loc[df["編號"] == i, "姓名"].iloc[0],
                        df.loc[df["編號"] == i, "飲料"].iloc[0],
                    ),
                )
                if st.button("刪除所選", disabled=not ids):
                    delete_orders(ids)
                    st.rerun()

        with tab2:
            by_drink = (
                df.groupby(["飲料", "甜度", "冰塊"], as_index=False)
                .agg(杯數=("杯數", "sum"), 金額=("金額", "sum"))
                .sort_values("杯數", ascending=False)
            )
            st.dataframe(by_drink, use_container_width=True, hide_index=True)
            st.bar_chart(df.groupby("飲料")["杯數"].sum())

        with tab3:
            by_person = df.groupby("姓名", as_index=False).agg(杯數=("杯數", "sum"), 應付金額=("金額", "sum"))
            st.dataframe(by_person, use_container_width=True, hide_index=True)

        buf = io.StringIO()
        df.to_csv(buf, index=False)
        st.download_button(
            "下載訂單 CSV（給店家／存檔）",
            buf.getvalue().encode("utf-8-sig"),
            file_name="drink_orders.csv",
            mime="text/csv",
        )

    if st.button("重新整理"):
        st.rerun()
