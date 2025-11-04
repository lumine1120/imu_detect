import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
import time

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun']  # 微软雅黑、黑体、宋体
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

class AngularVelocityPlotter:
    def __init__(self, csv_path, sample_rate=20, window_seconds=10):
        """
        初始化角速度绘图器
        
        参数:
            csv_path: CSV文件路径
            sample_rate: 采样率，每秒多少行数据（默认20）
            window_seconds: 滑动窗口大小（秒），默认10秒
        """
        self.csv_path = csv_path
        self.sample_rate = sample_rate
        self.interval = 1000 / sample_rate  # 毫秒
        self.window_seconds = window_seconds
        self.window_size = int(sample_rate * window_seconds)  # 窗口内的样本数
        self.speed_multiplier = 1.0  # 播放速度倍数
        
        # 读取CSV文件
        self.df = pd.read_csv(csv_path)
        
        # 打印CSV文件的列名
        print("\n" + "="*70)
        print("CSV File Columns:")
        for i, col in enumerate(self.df.columns):
            print(f"  Column {i}: {col}")
        print("="*70 + "\n")
        
        # 提取角速度数据（第6、7、8列）
        self.gyro_x = self.df.iloc[:, 5].values  # 角速度X(°/s)
        self.gyro_y = self.df.iloc[:, 6].values  # 角速度Y(°/s)
        self.gyro_z = self.df.iloc[:, 7].values  # 角速度Z(°/s)
        
        # 转换为数值类型（如果是字符串）
        self.gyro_x = pd.to_numeric(self.gyro_x, errors='coerce')
        self.gyro_y = pd.to_numeric(self.gyro_y, errors='coerce')
        self.gyro_z = pd.to_numeric(self.gyro_z, errors='coerce')
        
        # 打印前5行数据样本
        print("Sample data (first 5 rows):")
        print(f"{'Index':<8} {'Gyro_X':<15} {'Gyro_Y':<15} {'Gyro_Z':<15} {'Magnitude':<15}")
        print("-" * 70)
        
        # 计算角速度的模（平方和的平方根）
        self.gyro_magnitude = np.sqrt(self.gyro_x**2 + self.gyro_y**2 + self.gyro_z**2)
        
        # 打印前5行的角速度值
        for i in range(min(5, len(self.gyro_x))):
            mag = self.gyro_magnitude[i]
            print(f"{i:<8} {self.gyro_x[i]:<15.6f} {self.gyro_y[i]:<15.6f} {self.gyro_z[i]:<15.6f} {mag:<15.6f}")
        print("="*70 + "\n")
        
        # 数据总长度
        self.total_samples = len(self.gyro_x)
        
        # 当前索引
        self.current_index = 0
        
        # 暂停状态
        self.paused = False
        
        # 存储已显示的数据
        self.x_data = []
        self.y_x_data = []
        self.y_y_data = []
        self.y_z_data = []
        self.y_mag_data = []
        
        # 设置图形
        self.fig, self.ax = plt.subplots(figsize=(12, 6))
        self.ax.set_xlabel('Sample Points')
        self.ax.set_ylabel('Angular Velocity (°/s)')
        self.ax.set_title('Real-time Angular Velocity Data')
        self.ax.grid(True, alpha=0.3)
        
        # 初始化线条
        self.line_x, = self.ax.plot([], [], 'r-', label='X Angular Velocity', linewidth=2)
        self.line_y, = self.ax.plot([], [], 'g-', label='Y Angular Velocity', linewidth=2)
        self.line_z, = self.ax.plot([], [], 'b-', label='Z Angular Velocity', linewidth=2)
        self.line_mag, = self.ax.plot([], [], 'm-', label='Magnitude', linewidth=2)
        
        self.ax.legend(loc='upper right')
        
        # 添加状态文本
        self.status_text = self.ax.text(0.02, 0.98, '', transform=self.ax.transAxes,
                                       verticalalignment='top', fontsize=10,
                                       bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # 添加暂停/继续按钮事件
        self.fig.canvas.mpl_connect('key_press_event', self.on_key_press)
        
        # 更新状态显示
        self.update_status_text()
        
    def update_status_text(self):
        """更新状态文本"""
        status = f"Window: {self.window_seconds}s | Speed: {self.speed_multiplier}x"
        if self.paused:
            status += " | [PAUSED]"
        self.status_text.set_text(status)
        
    def on_key_press(self, event):
        """处理键盘事件"""
        if event.key == ' ':  # 空格键暂停/继续
            self.paused = not self.paused
            status = "Paused" if self.paused else "Resumed"
            print(f"\n{status} - Press SPACE to {'resume' if self.paused else 'pause'}")
            self.update_status_text()
            self.fig.canvas.draw()
            
        elif event.key == 'up':  # 增加播放速度
            self.speed_multiplier = min(self.speed_multiplier * 1.5, 10.0)
            self.interval = (1000 / self.sample_rate) / self.speed_multiplier
            print(f"\nSpeed: {self.speed_multiplier:.1f}x")
            self.update_status_text()
            self.fig.canvas.draw()
            
        elif event.key == 'down':  # 降低播放速度
            self.speed_multiplier = max(self.speed_multiplier / 1.5, 0.1)
            self.interval = (1000 / self.sample_rate) / self.speed_multiplier
            print(f"\nSpeed: {self.speed_multiplier:.1f}x")
            self.update_status_text()
            self.fig.canvas.draw()
            
        elif event.key == 'right':  # 增加窗口大小
            self.window_seconds = min(self.window_seconds + 5, 60)
            self.window_size = int(self.sample_rate * self.window_seconds)
            print(f"\nWindow size: {self.window_seconds}s")
            self.update_status_text()
            self.fig.canvas.draw()
            
        elif event.key == 'left':  # 减少窗口大小
            self.window_seconds = max(self.window_seconds - 5, 5)
            self.window_size = int(self.sample_rate * self.window_seconds)
            print(f"\nWindow size: {self.window_seconds}s")
            self.update_status_text()
            self.fig.canvas.draw()
    
    def init_animation(self):
        """初始化动画"""
        self.line_x.set_data([], [])
        self.line_y.set_data([], [])
        self.line_z.set_data([], [])
        self.line_mag.set_data([], [])
        return self.line_x, self.line_y, self.line_z, self.line_mag
    
    def update_animation(self, frame):
        """更新动画帧"""
        # 如果暂停，不更新数据
        if self.paused:
            return
        
        if self.current_index < self.total_samples:
            # 添加新数据点
            self.x_data.append(self.current_index)
            gx = self.gyro_x[self.current_index]
            gy = self.gyro_y[self.current_index]
            gz = self.gyro_z[self.current_index]
            gmag = self.gyro_magnitude[self.current_index]
            
            self.y_x_data.append(gx)
            self.y_y_data.append(gy)
            self.y_z_data.append(gz)
            self.y_mag_data.append(gmag)
            
            # 每隔1秒打印一次当前值
            if self.current_index % self.sample_rate == 0:
                print(f"[Index {self.current_index}] X={gx:.6f}, Y={gy:.6f}, Z={gz:.6f}, Mag={gmag:.6f}")
            
            # 实现滑动窗口：只保留窗口大小内的数据
            if len(self.x_data) > self.window_size:
                self.x_data.pop(0)
                self.y_x_data.pop(0)
                self.y_y_data.pop(0)
                self.y_z_data.pop(0)
                self.y_mag_data.pop(0)
            
            # 更新线条数据
            self.line_x.set_data(self.x_data, self.y_x_data)
            self.line_y.set_data(self.x_data, self.y_y_data)
            self.line_z.set_data(self.x_data, self.y_z_data)
            self.line_mag.set_data(self.x_data, self.y_mag_data)
            
            # 动态调整X轴范围（滑动窗口）
            if len(self.x_data) > 0:
                x_min = self.x_data[0]
                x_max = self.x_data[-1]
                x_range = x_max - x_min
                margin = x_range * 0.05 if x_range > 0 else 10
                self.ax.set_xlim(x_min - margin, x_max + margin)
            
            # 获取当前y轴数据范围
            if len(self.y_x_data) > 0:
                all_y_data = list(self.y_x_data) + list(self.y_y_data) + list(self.y_z_data) + list(self.y_mag_data)
                y_min = min(all_y_data)
                y_max = max(all_y_data)
                y_range = y_max - y_min
                margin = y_range * 0.1 if y_range > 0 else 1
                self.ax.set_ylim(y_min - margin, y_max + margin)
            
            self.current_index += 1
            
            # 显示进度（每2秒显示一次）
            if self.current_index % (self.sample_rate * 2) == 0:
                progress = (self.current_index / self.total_samples) * 100
                elapsed_time = self.current_index / self.sample_rate
                print(f"Progress: {progress:.1f}% | Time: {elapsed_time:.1f}s / {self.total_samples/self.sample_rate:.1f}s")
    
    def plot(self):
        """开始绘制动画"""
        print(f"Starting plot with {self.total_samples} data points")
        print(f"Sample rate: {self.sample_rate} Hz")
        print(f"Window size: {self.window_seconds} seconds ({self.window_size} samples)")
        print(f"Estimated duration: {self.total_samples / self.sample_rate:.1f} seconds")
        print("\n" + "="*70)
        print("CONTROLS:")
        print("  SPACE       - Pause/Resume animation")
        print("  UP/DOWN     - Increase/Decrease playback speed (0.1x - 10x)")
        print("  LEFT/RIGHT  - Decrease/Increase window size (5s - 60s)")
        print("="*70 + "\n")
        
        # 创建动画
        anim = FuncAnimation(
            self.fig,
            self.update_animation,
            init_func=self.init_animation,
            frames=self.total_samples,
            interval=self.interval,
            blit=False,  # 设置为False以允许坐标轴动态更新
            repeat=False
        )
        
        plt.tight_layout()
        plt.show()


def main():
    # 在这里写死CSV文件地址
    csv_file_path = r"D:\soft\Witmotion(V2025.10.22.0)\Record\2025-10-29\data2\data_2.csv"
    
    # 设置采样率（每秒多少行数据）
    sample_rate = 100  # 1秒100行数据
    
    # 设置滑动窗口大小（秒）
    window_seconds = 2  # 显示2秒的数据
    
    try:
        # 创建绘图器并开始绘制
        plotter = AngularVelocityPlotter(csv_file_path, sample_rate, window_seconds)
        plotter.plot()
    except FileNotFoundError:
        print(f"Error: File not found '{csv_file_path}'")
        print("Please check if the file path is correct")
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
