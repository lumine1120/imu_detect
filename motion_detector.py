# coding:UTF-8
"""
运动状态检测器
Motion State Detector

用于分析加速度数据并识别运动状态（静止、行走、跑步）
Analyzes acceleration data and recognizes motion states (stationary, walking, running)
"""

import queue
import threading
from collections import deque
import math


class MotionDetector:
    """运动状态检测器类 Motion Detector Class"""
    
    # 运动状态常量 Motion state constants
    STATE_UNKNOWN = "UNKNOWN"
    STATE_STATIONARY = "静止"  # 静止
    STATE_WALKING = "行走"        # 行走
    STATE_RUNNING = "跑步"        # 跑步
    
    def __init__(self, acc_queue, window_size=200, stationary_threshold=(0.8, 1.2), 
                 walking_threshold=(0.5, 2.0), running_threshold=2.0, log_to_file=True, log_file_path="motion_log.txt", enable_console_log=True):
        """
        初始化运动检测器
        
        参数:
            acc_queue: 加速度数据队列（从外部传入）
            window_size: 滑动窗口大小，用于保存最近N个数据点
            stationary_threshold: 静止状态的加速度范围 (min, max)
            walking_threshold: 行走状态的加速度范围 (min, max) - 0.5~2.0
            running_threshold: 跑步状态的最小加速度
            log_to_file: 是否保存日志到文件
            log_file_path: 日志文件路径
            enable_console_log: 是否打印日志到控制台
        """
        self.window_size = window_size
        self.stationary_range = stationary_threshold
        self.walking_range = walking_threshold
        self.running_threshold = running_threshold
        
        # 加速度数据队列（外部传入）
        self.acc_queue = acc_queue
        
        # 分析线程
        self.analysis_thread = None
        self.is_running = False
        
        # 当前状态
        self.current_state = self.STATE_UNKNOWN
        
        # 状态变化回调函数
        self.state_change_callback = None

        # 日志相关
        self.log_to_file = log_to_file
        self.log_file_path = log_file_path
        self.enable_console_log = enable_console_log
        if self.log_to_file:
            # 启动时清空日志文件
            with open(self.log_file_path, 'w', encoding='utf-8') as f:
                f.write("")

    def log(self, msg):
        if self.enable_console_log:
            print(msg)
        if self.log_to_file:
            with open(self.log_file_path, 'a', encoding='utf-8') as f:
                f.write(str(msg) + '\n')
        
    def start(self):
        """启动运动检测器 Start motion detector"""
        if not self.is_running:
            self.is_running = True
            self.analysis_thread = threading.Thread(target=self._analysis_loop, daemon=True)
            self.analysis_thread.start()
            print("Motion Detector started.")
    
    def stop(self):
        """停止运动检测器 Stop motion detector"""
        if self.is_running:
            self.is_running = False
            if self.analysis_thread:
                self.analysis_thread.join(timeout=2)
            print("Motion Detector stopped.")
    
    def set_state_change_callback(self, callback):
        """
        设置状态变化回调函数
        Set state change callback function
        
        参数:
            callback: 回调函数，接收参数 (new_state, avg_acc, recent_data)
        """
        self.state_change_callback = callback
    
    def get_current_state(self):
        """获取当前运动状态 Get current motion state"""
        return self.current_state
    
    def _analysis_loop(self):
        """
        分析循环（在独立线程中运行）
        Analysis loop (runs in separate thread)
        """
        # 保存最近N个加速度数据
        recent_acc = deque(maxlen=self.window_size)

        # 用于计数，每10条数据打印一次
        data_count = 0
        # 保存最新的时间戳和相对时间
        latest_timestamp = None
        latest_relative_time = None

        self.log("Motion analysis thread started...")

        while self.is_running:
            try:
                # 从队列中获取加速度数据字典，超时1秒
                acc_data = self.acc_queue.get(timeout=1)
                
                # 从字典中提取时间戳、相对时间和三轴加速度
                timestamp = acc_data.get('Timestamp')
                relative_time = acc_data.get('RelativeTime')
                acc_x = acc_data.get('AccX')
                acc_y = acc_data.get('AccY')
                acc_z = acc_data.get('AccZ')
                
                if acc_x is not None and acc_y is not None and acc_z is not None:
                    # 计算加速度总大小（向量模）
                    total_acc = math.sqrt(acc_x**2 + acc_y**2 + acc_z**2)
                    recent_acc.append(total_acc)
                    
                    # 更新最新的时间戳和相对时间
                    if timestamp:
                        latest_timestamp = timestamp
                    if relative_time is not None:
                        latest_relative_time = relative_time
                    
                    # 增加数据计数
                    data_count += 1
                
                # 至少需要一半的窗口大小才能开始分析
                min_data_points = max(5, self.window_size // 2)
                
                if len(recent_acc) >= min_data_points:
                    # 分析并更新状态
                    new_state = self._analyze_motion_state(recent_acc)
                    
                    # 如果状态发生变化，触发回调
                    if new_state != self.current_state:
                        avg_acc = sum(recent_acc) / len(recent_acc)
                        self.current_state = new_state
                        
                        # 打印状态变化
                        self._print_state_change(new_state, avg_acc, recent_acc)
                        
                        # 调用回调函数
                        if self.state_change_callback:
                            try:
                                self.state_change_callback(new_state, avg_acc, list(recent_acc))
                            except Exception as e:
                                print(f"Error in state change callback: {e}")
                    else:
                        # 每10条数据打印一次当前状态（100Hz数据率，每10条就是0.1秒）
                        if data_count % 1 == 0 and len(recent_acc) >= min_data_points:
                            latest_acc = total_acc  # 使用最新的加速度值
                            time_str = ""
                            if latest_timestamp:
                                time_str += f"CSV Time: {latest_timestamp}"
                            if latest_relative_time is not None:
                                if time_str:
                                    time_str += " | "
                                time_str += f"Relative: {latest_relative_time:.2f}s"
                            if time_str:
                                time_str += " | "
                            self.log(f"{time_str}Current State: {self.current_state} | Latest Acc: {latest_acc:.3f}")
                            
            except queue.Empty:
                # 队列为空，继续等待
                continue
            except Exception as e:
                print(f"Error in motion analysis loop: {e}")
        
        self.log("Motion analysis thread stopped.")
    
    def _analyze_motion_state(self, recent_acc):
        """
        分析运动状态
        Analyze motion state
        
        参数:
            recent_acc: 最近的加速度数据列表
            
        返回:
            运动状态
        
        判断规则:
            1. 90%以上数据在 0.8-1.2 范围 → 静止
            2. 否则，根据数据分布判断行走或跑步
               - 行走范围: 0.5-2.0
               - 跑步: >2.0
        """
        total_count = len(recent_acc)
        avg_acc = sum(recent_acc) / total_count
        
        # 统计静止范围的数据个数 (0.8-1.2)
        stationary_count = sum(1 for a in recent_acc 
                              if self.stationary_range[0] <= a <= self.stationary_range[1])
        
        # 判断是否为静止：90%以上数据在 0.8-1.2 范围
        if stationary_count / total_count >= 0.90:
            return self.STATE_STATIONARY
        
        # 不是静止，则只能是行走或跑步
        # 统计跑步范围的数据个数 (>2.0)
        running_count = sum(1 for a in recent_acc 
                           if a > self.running_threshold)
        
        # 统计行走范围的数据个数 (0.5-2.0) 
        walking_count = sum(1 for a in recent_acc 
                           if self.walking_range[0] <= a <= self.walking_range[1])
        
        # 如果跑步数据占比较大，判断为跑步
        if running_count / total_count >= 0.3:  # 30%以上数据>2.0，判断为跑步
            return self.STATE_RUNNING
        
        # 否则判断为行走（包括 0.5-0.8 和 0.8-2.0 的范围）
        else:
            return self.STATE_WALKING
    
    def _print_state_change(self, new_state, avg_acc, recent_data):
        """
        打印状态变化信息
        Print state change information
        """
        self.log(f"\n{'='*60}")
        self.log(f"Motion State Changed: {new_state}")
        self.log(f"Average Acceleration: {avg_acc:.3f} g")
        self.log(f"Recent data ({len(recent_data)} points): {[round(a, 2) for a in list(recent_data)]}")
        self.log(f"{'='*60}\n")
    
    def get_statistics(self):
        """
        获取当前统计信息
        Get current statistics
        """
        return {
            'current_state': self.current_state,
            'queue_size': self.acc_queue.qsize(),
            'is_running': self.is_running
        }


# 使用示例 Usage Example
if __name__ == "__main__":
    # 创建队列
    test_queue = queue.Queue()
    
    # 创建运动检测器（传入队列）
    detector = MotionDetector(test_queue)
    
    # 定义状态变化回调函数
    def on_state_change(state, avg_acc, recent_data):
        print(f"[Callback] State changed to: {state}")
    
    # 设置回调
    detector.set_state_change_callback(on_state_change)
    
    # 启动检测器
    detector.start()
    
    # 模拟添加数据
    import time
    import random
    
    print("Simulating stationary state...")
    for i in range(15):
        test_queue.put({'AccX': 0.1, 'AccY': 0.05, 'AccZ': 0.98})
        time.sleep(0.1)
    
    print("Simulating walking state...")
    for i in range(15):
        acc = random.uniform(1.3, 1.8)
        test_queue.put({'AccX': acc, 'AccY': 0.1, 'AccZ': 0.5})
        time.sleep(0.1)
    
    print("Simulating running state...")
    for i in range(15):
        acc = random.uniform(2.2, 3.0)
        test_queue.put({'AccX': acc, 'AccY': 0.5, 'AccZ': 1.0})
        time.sleep(0.1)
    
    # 停止检测器
    time.sleep(1)
    detector.stop()
    print(f"Final statistics: {detector.get_statistics()}")
