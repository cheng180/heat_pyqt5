import os
import pandas as pd
from flask import Flask, request, jsonify, send_file, render_template
from analysis import generate_quarterly_report, generate_single_month_report, get_power_usage
import threading
import webbrowser
import subprocess
import logging

app = Flask(__name__)

# 配置数据路径
DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
OUTPUT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(DATA_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# 在应用启动时生成季度报告
def initialize_report():
    try:
        generate_quarterly_report(DATA_FOLDER, OUTPUT_FOLDER)
        logging.info("季度报告已成功生成")
    except Exception as e:
        logging.error(f"生成季度报告时出错: {str(e)}")

# 首页 - 显示可用数据和功能说明
@app.route('/')
def index():
    # 获取所有数据文件
    csv_files = [f for f in os.listdir(DATA_FOLDER) if f.endswith('.csv')]
    months = sorted(set([f.split('_')[-1].split('.')[0] for f in csv_files]))
    
    return render_template('index.html', months=months)

# 获取单月数据API
@app.route('/api/get_power_usage')
def get_power_usage_api():
    month = request.args.get('month', 'January')
    time_val = request.args.get('time', '0.0')
    
    try:
        time_float = float(time_val)
        if time_float < 0 or time_float > 23.5:
            return jsonify({"error": "时间必须在0-23.5之间"}), 400
        
        # 将时间转换为半小时索引 (0-47)
        interval = int(time_float * 2)
        if interval < 0 or interval > 47:
            return jsonify({"error": "无效时间段"}), 400
        
        usage = get_power_usage(DATA_FOLDER, month, interval)
        if usage is None:
            return jsonify({"error": "找不到数据"}), 404
        
        return jsonify({
            "status": "success",
            "month": month,
            "time": time_float,
            "interval": interval,
            "power_usage": usage
        })
    except ValueError:
        return jsonify({"error": "无效时间格式"}), 400

# 获取单月图表API
@app.route('/api/get_month_chart')
def get_month_chart():
    month = request.args.get('month', 'January')
    
    # 生成图表文件路径
    chart_path = os.path.join(OUTPUT_FOLDER, f"{month}_chart.png")
    
    # 如果图表不存在或需要更新，则重新生成
    if not os.path.exists(chart_path):
        generate_single_month_report(DATA_FOLDER, month, OUTPUT_FOLDER)
    
    if not os.path.exists(chart_path):
        return jsonify({"error": "无法生成图表"}), 500
    
    return send_file(chart_path, mimetype='image/png')

# 获取季度图表API
@app.route('/api/get_quarter_chart')
def get_quarter_chart():
    chart_path = os.path.join(OUTPUT_FOLDER, "quarterly_usage.png")
    
    if not os.path.exists(chart_path):
        initialize_report()  # 尝试生成季度报告
    
    if not os.path.exists(chart_path):
        return jsonify({"error": "无法生成季度图表"}), 500
    
    return send_file(chart_path, mimetype='image/png')

# 在Windows系统打开浏览器
def open_browser(host, port):
    import webbrowser
    import time
    time.sleep(1)
    webbrowser.open(f'http://{host}:{port}')

if __name__ == '__main__':
    import socket
    
    # 获取本机IP地址
    host = [l for l in ([ip for ip in socket.gethostbyname_ex(socket.gethostname())[2] 
              if not ip.startswith("127.")][:1]) 
              if l]
    host = host[0][0] if host else '127.0.0.1'
    
    port = 5000
    
    logging.basicConfig(
        level=logging.INFO,
        format='[%(asctime)s] %(levelname)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 在启动时生成季度报告
    initialize_report()
    
    # 在Windows上自动打开浏览器
    if os.name == 'nt':
        threading.Thread(target=open_browser, args=(host, port)).start()
    
    # 启动Flask应用
    app.run(host='0.0.0.0', port=port, debug=False)
