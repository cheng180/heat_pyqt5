import pandas as pd
import matplotlib.pyplot as plt
import glob
import os
import numpy as np

# 1️⃣ CSV 文件路径
folder_path = r"D:\xitong_work\data"

# 2️⃣ 获取所有 CSV 文件
all_files = sorted(glob.glob(os.path.join(folder_path, "*.csv")))
print("共找到文件:", len(all_files))
for f in all_files:
    print(os.path.basename(f))

if len(all_files) == 0:
    print("⚠️ 没有找到任何 CSV 文件，请检查路径！")
    exit()

# 3️⃣ 创建画布
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
axes = axes.flatten()
quarters = ["Q1 (Jan–Mar)", "Q2 (Apr–Jun)", "Q3 (Jul–Sep)", "Q4 (Oct–Dec)"]

# 4️⃣ 每季度 3 个文件
for i in range(4):
    start = i * 3
    end = start + 3
    quarter_files = all_files[start:end]
    ax = axes[i]

    monthly_data = []

    for file in quarter_files:
        # 读取 CSV
        df = pd.read_csv(file, header=None)
        # 假设电力数据在第 3 列到最后（从 0 开始计数）
        # 每行求和得到半小时总耗电
        half_hour_sum = df.iloc[:, 3].tolist()  # 这里根据你的 CSV 第4列是总耗电
        # 如果每行多列都要累加，可以用 df.iloc[:,3:18].sum(axis=1)
        monthly_data.append(half_hour_sum)
        month_name = os.path.basename(file).split("_")[-1].split(".")[0]
        ax.plot(half_hour_sum, label=month_name)

    # 计算季度平均
    quarter_avg = np.mean(monthly_data, axis=0)
    ax.plot(quarter_avg, label="Quarter Avg", linestyle='--', linewidth=2, color='black')

    ax.set_title(quarters[i])
    ax.set_xlabel("Half-hour Interval")
    ax.set_ylabel("Power Usage")
    ax.legend()

plt.tight_layout()

# 5️⃣ 保存图片
output_folder = r"D:\xitong_work\output"
os.makedirs(output_folder, exist_ok=True)
save_path = os.path.join(output_folder, "quarterly_usage.png")
plt.savefig(save_path, dpi=300)
print(f"✅ 图已保存到: {save_path}")

plt.show()
