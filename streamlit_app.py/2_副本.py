import streamlit as st
import math

# 设置页面风格
st.set_page_config(page_title="电炉补偿智能计算器", layout="wide")

def get_tan(cos_val):
    if cos_val >= 1 or cos_val <= 0: return 0
    return math.tan(math.acos(cos_val))

st.title("⚡ 电炉无功补偿·全变量反推小程序")
st.markdown("---")

# 第一部分：档位联动
st.sidebar.header("变压器档位设定")
tap = st.sidebar.slider("选择当前运行档位", 1, 47, 40)
# 线性电压映射（根据你提供的 100.1V-273.9V）
v_map = 100.1 + (tap - 1) * ((273.9 - 100.1) / 46)
u_actual = st.sidebar.number_input("手动修正运行电压 (V)", value=float(max(v_map, 300.0)))
st.sidebar.info(f"当前计算电压：{u_actual} V")

# 第二部分：输入参数（这是核心，填 0 的项会被自动计算）
st.subheader("📝 输入参数 (留空项为 0，程序将自动反推)")
c1, c2, c3 = st.columns(3)

with c1:
    p = st.number_input("有功功率 P (kW)", value=52000.0)
    cos1 = st.number_input("自然功率因数 cosφ1", value=0.55)
    cos2 = st.number_input("目标功率因数 cosφ2", value=0.90)

with c2:
    u_n = st.number_input("电容器额定电压 Un (V)", value=380.0)
    u_term = st.number_input("电容器端电压 Ut (V)", value=330.0)
    k = st.number_input("电抗率 K (%)", value=1.0) / 100

with c3:
    qn = st.number_input("安装容量 Qn (kVar)", value=0.0)
    st.write("---")
    calculate = st.button("🚀 执行智能推演")

# 第三部分：反推逻辑引擎
if calculate:
    st.markdown("---")
    try:
        # 模式1：求安装容量 (Qn 为 0)
        if qn == 0:
            qc = p * (get_tan(cos1) - get_tan(cos2))
            q_real = qc / (1 - k)
            qn_res = q_real * (u_n / u_term)**2
            st.success(f"### 计算结果：建议安装容量 Qn = {qn_res:.0f} kVar")
            st.metric("有效需求 Qc", f"{qc:.1f} kVar")

        # 模式2：反推目标功率因数 (cos2 为 0)
        elif cos2 == 0 and qn > 0:
            q_real = qn / ((u_n / u_term)**2)
            qc_avail = q_real * (1 - k)
            tan2 = get_tan(cos1) - (qc_avail / p)
            cos2_res = math.cos(math.atan(tan2)) if tan2 > 0 else 1.0
            st.warning(f"### 反推结果：当前容量能补偿到 cosφ2 = {cos2_res:.4f}")

        # 模式3：反推支持的有功功率 (P 为 0)
        elif p == 0 and qn > 0:
            q_real = qn / ((u_n / u_term)**2)
            qc_avail = q_real * (1 - k)
            p_res = qc_avail / (get_tan(cos1) - get_tan(cos2))
            st.success(f"### 反推结果：该补偿规模支持最大 P = {p_res:.2f} kW")

    except Exception as e:
        st.error(f"逻辑冲突，请确保输入了足够的已知项。错误：{e}")

# 变压器容量校核看板
st.sidebar.markdown("---")
st.sidebar.subheader("变压器状态")
s_now = p / (cos2 if cos2 > 0 else 0.55)
st.sidebar.metric("当前负荷", f"{s_now:.0f} kVA")
if s_now > 48000 * 1.3:
    st.sidebar.error("❌ 已超过1.3倍过载！")
else:
    st.sidebar.success("✅ 运行范围安全")
