import matplotlib
matplotlib.use('Agg')  # Sử dụng backend không giao diện đồ họa

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from datetime import datetime
import sqlite3
import numpy as np
import matplotlib.pyplot as plt
import io
from sklearn.linear_model import LinearRegression

app = Flask(__name__)
CORS(app)

# Khởi tạo cơ sở dữ liệu SQLite
DB_NAME = 'temperature_data.db'



def init_db():
    """
    Tạo bảng trong cơ sở dữ liệu nếu chưa tồn tại
    """
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS temperature_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            temperature REAL NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


@app.route('/data', methods=['POST'])
def receive_data():
    """
    Nhận dữ liệu nhiệt độ từ ESP32 và lưu trữ vào SQLite
    """
    try:
        data = request.get_json()
        if not data or 'temperature' not in data:
            return jsonify({'error': 'Temperature not provided or invalid data format'}), 400

        # Chuyển đổi nhiệt độ thành số
        try:
            temperature = float(data['temperature'])
        except ValueError:
            return jsonify({'error': 'Temperature must be a valid number'}), 400

        # Lưu dữ liệu vào cơ sở dữ liệu
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('INSERT INTO temperature_data (temperature) VALUES (?)', (temperature,))
        conn.commit()
        conn.close()

        return jsonify({'message': 'Data received and stored', 'stored_temperature': temperature}), 200
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': 'Failed to store data'}), 500


@app.route('/get-temperature', methods=['GET'])
def get_temperature():
    """
    Trả về danh sách nhiệt độ được lưu trong cơ sở dữ liệu, sắp xếp theo thời gian
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('SELECT temperature, timestamp FROM temperature_data ORDER BY timestamp DESC')
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return jsonify({'error': 'No temperature data available'}), 404

        # Chuyển đổi kết quả thành JSON
        data = [{'temperature': row[0], 'timestamp': row[1]} for row in rows]
        return jsonify({'temperature_history': data}), 200
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': 'Failed to retrieve data'}), 500


@app.route('/plot-temperature', methods=['GET'])
def plot_temperature():
    """
    Vẽ biểu đồ nhiệt độ dựa trên dữ liệu trong SQLite, sử dụng numpy
    """
    try:
        # Lấy dữ liệu từ cơ sở dữ liệu
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('SELECT temperature, timestamp FROM temperature_data ORDER BY timestamp ASC')
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return jsonify({'error': 'No data available to plot'}), 404

        # Chuẩn bị dữ liệu với numpy
        temperatures = np.array([row[0] for row in rows])  # Trục y: Nhiệt độ
        timestamps = np.array([row[1] for row in rows])    # Trục x: Thời gian

        # Vẽ biểu đồ nhiệt độ
        plt.figure(figsize=(10, 6))
        plt.plot(timestamps, temperatures, marker='o', label='Temperature (°C)', color='blue')

        # Định dạng biểu đồ
        plt.title('Temperature Trend')
        plt.xlabel('Timestamp')  # Nhãn trục x
        plt.ylabel('Temperature (°C)')  # Nhãn trục y
        plt.xticks(rotation=45, ha='right')  # Xoay nhãn x để dễ đọc hơn
        plt.grid(True)  # Hiển thị lưới
        plt.legend()  # Hiển thị chú thích
        plt.tight_layout()  # Căn chỉnh đồ thị để không bị tràn ra ngoài

        # Lưu biểu đồ vào một buffer
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        plt.close()

        # Trả về biểu đồ dưới dạng tệp hình ảnh
        return send_file(buf, mimetype='image/png', as_attachment=False, download_name='temperature_plot.png')
    except Exception as e:
        print(f"Error while plotting: {e}")
        return jsonify({'error': 'Failed to generate plot'}), 500


@app.route('/predict-temperature', methods=['GET'])
def predict_temperature():
    """
    Dự đoán nhiệt độ ngày tiếp theo dựa trên dữ liệu trong SQLite
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('SELECT temperature FROM temperature_data ORDER BY timestamp ASC')
        rows = cursor.fetchall()
        conn.close()

        # Kiểm tra nếu không đủ dữ liệu
        if len(rows) < 2:
            return jsonify({'error': 'Not enough data to make a prediction'}), 400

        # Chuẩn bị dữ liệu x (ngày) và y (nhiệt độ)
        temps = [row[0] for row in rows]
        days = list(range(1, len(temps) + 1))

        # Huấn luyện mô hình Linear Regression
        x = np.array(days).reshape(-1, 1)
        y = np.array(temps).reshape(-1, 1)
        model = LinearRegression()
        model.fit(x, y)

        # Dự đoán nhiệt độ cho ngày tiếp theo
        next_day = np.array([[len(temps) + 1]])
        predicted_temp = model.predict(next_day)[0][0]

        return jsonify({
            'message': 'Prediction successful',
            'predicted_temperature': round(predicted_temp, 2)
        }), 200
    except Exception as e:
        print(f"Error during prediction: {e}")
        return jsonify({'error': 'Prediction failed'}), 500


@app.route('/delete-data', methods=['DELETE'])
def delete_data():
    """
    Xóa toàn bộ dữ liệu nhiệt độ trong cơ sở dữ liệu
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM temperature_data')
        conn.commit()
        conn.close()
        
        return jsonify({'message': 'All data has been deleted successfully'}), 200
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': 'Failed to delete data'}), 500

@app.route('/plot-temperature-period', methods=['GET'])
def plot_temperature_period():
    """
    Vẽ biểu đồ nhiệt độ theo ngày hoặc tuần dựa trên tham số `period`
    """
    try:
        # Lấy tham số period từ query string (mặc định là 'all')
        period = request.args.get('period', 'all').lower()

        # Kết nối cơ sở dữ liệu và lấy dữ liệu
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        if period == 'day':
            cursor.execute('''
                SELECT temperature, timestamp
                FROM temperature_data
                WHERE timestamp >= datetime('now', '-1 day')
                ORDER BY timestamp ASC
            ''')
        elif period == 'week':
            cursor.execute('''
                SELECT temperature, timestamp
                FROM temperature_data
                WHERE timestamp >= datetime('now', '-7 day')
                ORDER BY timestamp ASC
            ''')
        else:
            # Lấy tất cả dữ liệu nếu không có tham số
            cursor.execute('SELECT temperature, timestamp FROM temperature_data ORDER BY timestamp ASC')

        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return jsonify({'error': 'No data available for the specified period'}), 404

        # Chuẩn bị dữ liệu với numpy
        temperatures = np.array([row[0] for row in rows])  # Trục y: Nhiệt độ
        timestamps = [row[1] for row in rows]             # Trục x: Thời gian (string)

        # Vẽ biểu đồ nhiệt độ
        plt.figure(figsize=(10, 6))
        plt.plot(timestamps, temperatures, marker='o', label='Temperature (°C)', color='blue')

        # Định dạng biểu đồ
        plt.title(f'Temperature Trend ({period.capitalize()})')
        plt.xlabel('Timestamp')  # Nhãn trục x
        plt.ylabel('Temperature (°C)')  # Nhãn trục y
        plt.xticks(rotation=45, ha='right')  # Xoay nhãn x để dễ đọc hơn
        plt.grid(True)  # Hiển thị lưới
        plt.legend()  # Hiển thị chú thích
        plt.tight_layout()  # Căn chỉnh đồ thị để không bị tràn ra ngoài

        # Lưu biểu đồ vào một buffer
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        plt.close()

        # Trả về biểu đồ dưới dạng tệp hình ảnh
        return send_file(buf, mimetype='image/png', as_attachment=False, download_name=f'temperature_plot_{period}.png')
    except Exception as e:
        print(f"Error while plotting for period {period}: {e}")
        return jsonify({'error': 'Failed to generate plot for the specified period'}), 500


if __name__ == '__main__':
    # Khởi tạo cơ sở dữ liệu trước khi chạy server
    init_db()
    # Chạy server Flask trên tất cả các IP và cổng 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
