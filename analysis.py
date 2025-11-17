import pandas as pd
import matplotlib.pyplot as plt
import glob
import os
import numpy as np

def find_month_file(data_folder, target_month):
    """寻找指定月份的CSV文件"""
    pattern = os.path.join(data_folder, f"*_{target_month}.csv")
    files = glob.glob(pattern)
    
    if not files:
        pattern = os.path.join(data_folder, f"*{target_month}.csv")
        files = glob.glob(pattern)
    
    return files[0] if files else None

def get_power_usage(data_folder, month, interval):
    """获取指定月份和时间点的耗电量"""
    file_path = find_month_file(data_folder, month)
    if not file_path:
        return None
    
    try:
        df = pd.read_csv(file_path, header=None)
        
        # 确保间隔在合理范围内
        if interval < 0 or interval > 47:
            return None
        
        # 提取特定间隔的电耗
        if len(df) >= interval:
            # 只获取第一个匹配项（模拟数据）
            return df.iloc[interval, 3]
        
        # 如果数据量不足，返回第一个点的值
        return df.iloc[0, 3]
    except Exception as e:
        print(f"读取文件时出错: {e}")
        return None

def generate_quarterly_report(data_folder, output_folder):
    """生成季度电力耗量图表"""
    # 获取所有 CSV 文件
    all_files = sorted(glob.glob(os.path.join(data_folder, "*.csv")))
    
    if len(all_files) < 4:  # 至少需要4个文件
        print("⚠️ 文件不足，无法生成季度报告")
        return
    
    print(f"共找到文件: {len(all_files)}")
    
    # 创建画布
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes = axes.flatten()
    quarters = ["Q1 (Jan–Mar)", "Q2 (Apr–Jun)", "Q3 (Jul–Sep)", "Q4 (Oct–Dec)"]
    quarter_month_map = {
        0: ["January", "February", "March"],
        1: ["April", "May", "June"],
        2: ["July", "August", "September"],
        3: ["October", "November", "December"]
    }

    # 每季度 3 个文件
    for i in range(4):
        start = i * 3
        end = start + 3
        quarter_files = all_files[start:end] if end <= len(all_files) else []
        ax = axes[i]
        
        if not quarter_files:
            continue

        monthly_data = []

        for file in quarter_files:
            # 读取 CSV
            try:
                df = pd.read_csv(file, header=None)
                # 假设电力数据在第 4 列
                half_hour_sum = df.iloc[:, 3].tolist()
                monthly_data.append(half_hour_sum)
                month_name = os.path.basename(file).split("_")[-1].split(".")[0]
                ax.plot(half_hour_sum, label=month_name)
            except Exception as e:
                print(f"处理文件 {file} 时出错: {e}")
                continue

        # 计算季度平均
        if monthly_data:
            quarter_avg = np.mean(np.array(monthly_data), axis=0)
            ax.plot(quarter_avg, label=f"{quarters[i]} Avg", 
                    linestyle='--', linewidth=2, color='black')

        ax.set_title(quarters[i])
        ax.set_xlabel("Half-hour Interval")
        ax.set_ylabel("Power Usage (kWh)")
        ax.legend()
        ax.grid(alpha=0.3)

    plt.tight_layout()

    # 保存图片
    save_path = os.path.join(output_folder, "quarterly_usage.png")
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"季度图表已保存到: {save_path}")
    plt.close(fig)  # 关闭图形释放内存

def generate_single_month_report(data_folder, month_name, output_folder):
    """生成单个月份的电力耗量图表"""
    file_path = find_month_file(data_folder, month_name)
    if not file_path:
        print(f"⚠️ 找不到月份 {month_name} 的数据文件")
        return
    
    try:
        df = pd.read_csv(file_path, header=None)
        # 假设电力数据在第 4 列
        power_data = df.iloc[:, 3].tolist()
        
        plt.figure(figsize=(12, 6))
        
        # 为每个时间点创建标签
        intervals = range(len(power_data))
        time_labels = [f"{(i//2):02d}:{(i%2*30):02d}" for i in intervals]
        
        # 每4个点取一个标签以减少密度
        display_indices = range(0, len(time_labels), 4)
        
        # 绘制图表
        plt.plot(intervals, power_data, color='#1f77b4', linewidth=1.5)
        
        # 标记峰值
        max_val = max(power_data)
        max_idx = power_data.index(max_val)
        plt.scatter(max_idx, max_val, color='red', s=80, zorder=5)
        plt.annotate(f'Max: {max_val:.2f}kWh', 
                     xy=(max_idx, max_val),
                     xytext=(max_idx+2, max_val-5),
                     arrowprops=dict(facecolor='red', shrink=0.05))
        
        # 添加网格和标签
        plt.xticks(display_indices, [time_labels[i] for i in display_indices], rotation=45)
        plt.xlabel("Time of Day (HH:MM)", fontsize=12)
        plt.ylabel("Power Usage (kWh)", fontsize=12)
        plt.title(f"Power Usage in {month_name}", fontsize=16)
        plt.grid(True, linestyle='--', alpha=0.5)
        plt.tight_layout()
        
        # 保存图片
        save_path = os.path.join(output_folder, f"{month_name}_chart.png")
        plt.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close()
        print(f"单月图表已保存到: {save_path}")
        return save_path
    except Exception as e:
        print(f"生成单月图表时出错: {str(e)}")
        return None
