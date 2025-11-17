# plot_view.py (修正版)
# ------------------------
# 电力数据可视化模块（增强 NaN 与边界处理）
# 支持数字年月与英文月份输入
# ------------------------

import os
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from analysis import find_month_file

# 月份表
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]


def parse_month_name(month_name):
    """
    识别 month_name：支持 '201806' / '2018-06' / '06' / 'June' 等。
    返回 (month_num, month_label) 或 (None, None)
    """
    if not month_name or not isinstance(month_name, str):
        return None, None

    # 尝试 201806 或 2018-06 或 2018.06 等
    m = re.search(r"(\d{4})\D?(\d{2})", month_name)
    if m:
        mm = int(m.group(2))
        if 1 <= mm <= 12:
            return mm, MONTHS[mm - 1]

    # 纯两位月 '06'
    m2 = re.match(r"^0?([1-9]|1[0-2])$", month_name)
    if m2:
        mm = int(m2.group(0))
        return mm, MONTHS[mm - 1]

    # 英文月份（部分匹配）
    for i, label in enumerate(MONTHS):
        if label.lower() in month_name.lower():
            return i + 1, label

    return None, None


def _read_power_column(filepath):
    """
    从 CSV 中读取第4列（index=3）作为功率序列，返回 numpy array（float）。
    对缺失值做填充：NaN -> 0.0。
    """
    try:
        df = pd.read_csv(filepath, header=None)
    except Exception as e:
        raise RuntimeError(f"读取文件失败: {filepath} -> {e}")

    if df.shape[1] <= 3:
        # 列不足
        raise RuntimeError(f"文件 {os.path.basename(filepath)} 列数不足，期望第4列存在")

    arr = df.iloc[:, 3].astype(float).to_numpy()
    # 将 NaN 转为 0，避免绘图或排序时报错
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    return arr


def get_monthly_average_profile(data_folder, month_name):
    """
    计算指定月份分时功率曲线，以及前两月的平均曲线（若存在）。
    返回 (cur_power_list, prev_avg_list_or_None, prev_months_list)
    如果找不到当前月数据，返回 (None, None, None)
    """
    month_num, month_label = parse_month_name(str(month_name))
    if not month_num:
        print(f"[plot_view] 无法识别月份: {month_name}")
        return None, None, None

    # 当前月文件（尽量允许数字名或英文名匹配）
    cur_file = find_month_file(data_folder, str(month_name))
    # 如果没找到，尝试用英文月份名匹配（例如用户选择 '201806'，但文件名是 'June.csv'）
    if not cur_file:
        cur_file = find_month_file(data_folder, month_label)

    if not cur_file or not os.path.exists(cur_file):
        print(f"[plot_view] 找不到 {month_name} 对应的数据文件（尝试匹配: {month_label}）")
        return None, None, None

    cur_arr = _read_power_column(cur_file)

    # 计算前两个月标签（按照月序回溯）
    prev_months = []
    for offset in range(2, 0, -1):  # 2,1 -> 保证顺序为 (month-2, month-1)
        prev_num = month_num - offset
        # 跨年处理
        while prev_num <= 0:
            prev_num += 12
        prev_months.append(MONTHS[prev_num - 1])

    prev_arrays = []
    for pm in prev_months:
        f = find_month_file(data_folder, pm)
        if not f:
            # 也尝试直接使用 yyyyMM 格式（例如 data folder 有 201804 而非 April）
            # 如果用户用数字月份输入，尝试构造可能的 filename 前缀
            # 这里不做额外猜测，若没有文件则跳过
            print(f"[plot_view] 未找到前月数据: {pm}（跳过）")
            continue
        try:
            arr = _read_power_column(f)
            prev_arrays.append(arr)
        except Exception as e:
            print(f"[plot_view] 读取前月 {pm} 失败: {e}")
            continue

    prev_avg = None
    if prev_arrays:
        # 可能长度不一，取最小长度并裁剪以保证可以求平均
        min_len = min(a.size for a in prev_arrays + [cur_arr])
        if min_len <= 0:
            prev_avg = None
        else:
            trimmed = [a[:min_len] for a in prev_arrays]
            prev_avg = np.mean(np.vstack(trimmed), axis=0)
            # 如果当前数组长于 min_len，则裁剪 current 为同长度（绘图时保持一致）
            if cur_arr.size > min_len:
                cur_arr = cur_arr[:min_len]

    # 返回 Python 列表（便于后续处理/保存）
    return cur_arr.tolist(), (prev_avg.tolist() if prev_avg is not None else None), prev_months


def plot_monthly_comparison(data_folder, month_name, output_folder="output"):
    """
    生成折线图与饼图，保存到 output_folder，并返回两个路径。
    已经对 NaN、长度不一致、缺少前月等情况做了处理与保护。
    """
    os.makedirs(output_folder, exist_ok=True)

    cur, prev, prev_months = get_monthly_average_profile(data_folder, month_name)
    if cur is None:
        raise ValueError(f"无法找到 {month_name} 的数据文件或数据无效")

    cur_arr = np.array(cur, dtype=float)
    # 再次确保 NaN 被替换
    cur_arr = np.nan_to_num(cur_arr, nan=0.0, posinf=0.0, neginf=0.0)

    # ---------- 折线图 ----------
    fig1, ax1 = plt.subplots(figsize=(8, 5))
    x = np.arange(cur_arr.size)
    ax1.plot(x, cur_arr, label=f"{month_name}", color='tab:blue', linewidth=2)

    if prev is not None:
        prev_arr = np.array(prev, dtype=float)
        prev_arr = np.nan_to_num(prev_arr, nan=0.0, posinf=0.0, neginf=0.0)
        # 若长度不一致则裁剪到最小长度
        minlen = min(prev_arr.size, cur_arr.size)
        if minlen <= 0:
            # 没有有效前月数据
            prev_arr = None
        else:
            if prev_arr.size != minlen:
                prev_arr = prev_arr[:minlen]
            if cur_arr.size != minlen:
                cur_arr = cur_arr[:minlen]
            ax1.plot(np.arange(minlen), prev_arr, label=f"平均({', '.join(prev_months)})",
                     color='tab:orange', linestyle='--', linewidth=2)

    ax1.set_title("日均用电量分时折线图", fontsize=12)
    ax1.set_xlabel("半小时段 (0–n)")
    ax1.set_ylabel("用电量 (kWh)")
    ax1.legend()
    ax1.grid(True, linestyle='--', alpha=0.5)

    line_chart_path = os.path.join(output_folder, f"{month_name}_line_chart.png")
    fig1.savefig(line_chart_path, bbox_inches='tight', dpi=150)
    plt.close(fig1)

    # ---------- 饼图 (Top 3) ----------
    fig2, ax2 = plt.subplots(figsize=(6, 6))

    if cur_arr.size == 0:
        raise RuntimeError("当前月数据长度为0，无法绘制饼图")

    # sort indices by value descending
    idx_sorted = np.argsort(cur_arr)[::-1]
    # ensure indices are integers
    idx_sorted = idx_sorted.astype(int)

    # If less than 4 points, just show all as pie slices
    if cur_arr.size <= 3:
        values = cur_arr
        labels = [f"时段 {i}" for i in range(cur_arr.size)]
    else:
        top3_idx = idx_sorted[:3]
        top_values = cur_arr[top3_idx]
        other_sum = float(cur_arr[idx_sorted[3:]].sum())
        values = list(top_values) + [other_sum]
        labels = [f"时段 {int(i)}" for i in top3_idx] + ["其他"]

    # If values sum to 0 (all zeros), avoid pie plotting error
    if np.isclose(np.sum(values), 0.0):
        # fallback: plot equal slices or raise informative error
        labels = ["无有效用电数据"]
        values = [1.0]

    ax2.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
    ax2.set_title(f"{month_name} 日均用电量分时饼图 (Top3)")

    pie_chart_path = os.path.join(output_folder, f"{month_name}_pie_chart.png")
    fig2.savefig(pie_chart_path, bbox_inches='tight', dpi=150)
    plt.close(fig2)

    print(f"[plot_view] 生成：{line_chart_path}, {pie_chart_path}")
    return line_chart_path, pie_chart_path


# ================= 测试入口 =================
if __name__ == "__main__":
    data_folder = "data"
    output_folder = "output"
    month_name = "201804"  # 或 "April"
    try:
        lp, pp = plot_monthly_comparison(data_folder, month_name, output_folder)
        print("完成：", lp, pp)
    except Exception as e:
        print("错误：", e)
