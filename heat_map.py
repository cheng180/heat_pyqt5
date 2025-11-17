import os
import glob
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

DATA_FOLDER = "./data"
OUTPUT_FOLDER = "./output"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def load_monthly_power(file_path):
    """读取 CSV 的第 4 列（索引 3），返回半小时序列"""
    df = pd.read_csv(file_path, header=None)
    if df.shape[1] < 4:
        raise ValueError(f"文件列数不足 4 列: {file_path}")
    return df.iloc[:, 3].values   # 只取第 4 列


def build_heatmap_matrix(files):
    """构建热力图的 DataFrame，每行=月份，每列=半小时区间"""
    all_data = []
    month_names = []

    max_len = 0

    # 读取并存储每个月的数据
    for f in files:
        arr = load_monthly_power(f)
        all_data.append(arr)
        month_name = os.path.basename(f).split("_")[-1].split(".")[0]
        month_names.append(month_name)

        max_len = max(max_len, len(arr))

    # 对齐不同长度：不足的用 NaN 填充
    aligned = []
    for arr in all_data:
        if len(arr) < max_len:
            padded = list(arr) + [None] * (max_len - len(arr))
        else:
            padded = arr
        aligned.append(padded)

    # 创建 DataFrame
    df = pd.DataFrame(aligned, index=month_names)
    df.columns = [f"T{i}" for i in range(max_len)]
    return df


if __name__ == "__main__":
    # 搜索所有 2018 CSV
    files = sorted(glob.glob(os.path.join(DATA_FOLDER, "GenerationbyFuelType_2018*.csv")))

    if not files:
        print("❌ 未找到 2018 年的 CSV 文件")
        exit()

    print(f"✅ 共找到 {len(files)} 个 CSV 文件：")
    for f in files:
        print("   -", os.path.basename(f))

    # 构建热力图矩阵
    df = build_heatmap_matrix(files)

    # 绘制热力图
    plt.figure(figsize=(16, 8))
    sns.heatmap(df, cmap="viridis", linewidths=0.3, linecolor='gray')

    plt.title("Monthly Half-Hour Power Usage Heatmap (2018)", fontsize=16)
    plt.xlabel("Half-Hour Interval")
    plt.ylabel("Month")

    save_path = os.path.join(OUTPUT_FOLDER, "power_heatmap_2018.png")
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()

    print("✅ 热力图已保存到：", save_path)
