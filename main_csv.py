# coding:UTF-8
"""
主程序 - CSV数据运动状态检测
Main Program - Motion State Detection from CSV Data

从CSV文件读取加速度数据，使用MotionDetector进行运动状态检测
Read acceleration data from CSV file and detect motion state using MotionDetector
"""

import queue
import time
from read_from_csv import CSVDataReader
from motion_detector import MotionDetector


def on_motion_state_change(state, avg_acc, recent_data):
    """
    运动状态变化回调函数
    Motion state change callback function
    
    参数:
        state: 新的运动状态
        avg_acc: 平均加速度
        recent_data: 最近的加速度数据列表
    """
    # 打印醒目的状态变化提示
    print(f"\n{'🔔'*30}")
    print(f"🏃 MOTION STATE CHANGED 🏃")
    print(f"{'🔔'*30}")
    print(f"📊 New State: {state}")
    print(f"📈 Average Acceleration: {avg_acc:.3f} g")
    print(f"📉 Data Points: {len(recent_data)}")
    print(f"🔢 Recent values: {[round(a, 2) for a in recent_data[-5:]]}")  # 显示最近5个值
    
    # 根据状态显示不同的图标
    if state == "STATIONARY":
        print(f"🧍 Status: Person is STANDING STILL")
    elif state == "WALKING":
        print(f"🚶 Status: Person is WALKING")
    elif state == "RUNNING":
        print(f"🏃 Status: Person is RUNNING")
    
    print(f"{'='*70}\n")


def main():
    """主函数 Main function"""
    
    print("="*70)
    print("🎯 Motion State Detection from CSV File")
    print("="*70)
    
    # CSV文件路径
    csv_file_path = r"D:\soft\Witmotion(V2025.10.22.0)\Record\2025-10-29\15-18-01-632-data3\data_3.csv"
    
    print(f"\n📁 CSV File: {csv_file_path}")
    print(f"📊 Reading acceleration data from columns 4, 5, 6 (AccX, AccY, AccZ)")
    
    # 创建共享队列
    acc_data_queue = queue.Queue()
    
    # 创建CSV数据读取器
    print(f"\n🔧 Initializing CSV Data Reader...")
    print(f"📊 Data rate: 10 rows/second (0.1s interval)")
    csv_reader = CSVDataReader(
        csv_file_path=csv_file_path,
        acc_queue=acc_data_queue,
        delay=0.1  # 每条数据间隔0.1秒，匹配真实采集速率（10行/秒）
    )
    
    # 创建运动检测器
    print(f"🔧 Initializing Motion Detector...")
    motion_detector = MotionDetector(
        acc_queue=acc_data_queue
        # stationary_threshold=(0.8, 1.2),   # 静止阈值范围
        # walking_threshold=(1.2, 2.0),      # 行走阈值范围
        # running_threshold=2.0              # 跑步阈值
    )
    
    # 设置状态变化回调
    motion_detector.set_state_change_callback(on_motion_state_change)
    
    print(f"\n{'='*70}")
    print(f"🚀 Starting Motion Detection System...")
    print(f"{'='*70}\n")
    
    # 启动运动检测器
    motion_detector.start()
    time.sleep(0.5)  # 等待检测器启动
    
    # 启动CSV读取器
    csv_reader.start()
    
    try:
        # 持续运行直到CSV读取完成
        while csv_reader.is_running:
            time.sleep(1)
            
            # 显示进度
            progress = csv_reader.get_progress()
            stats = motion_detector.get_statistics()
            
            print(f"📊 Progress: {progress['processed_rows']} rows | "
                  f"Queue: {stats['queue_size']} items | "
                  f"Current State: {stats['current_state']}")
        
        # CSV读取完成后，等待队列处理完所有数据
        print(f"\n⏳ CSV reading completed, waiting for queue to be processed...")
        while not acc_data_queue.empty():
            time.sleep(0.5)
            print(f"📊 Remaining queue items: {acc_data_queue.qsize()}")
        
        # 额外等待一段时间确保最后的数据被处理
        print(f"⏳ Waiting for final data processing...")
        time.sleep(2)
        
    except KeyboardInterrupt:
        print(f"\n\n⚠️  Program interrupted by user (Ctrl+C)")
    
    finally:
        # 停止所有组件
        print(f"\n{'='*70}")
        print(f"🛑 Shutting down...")
        print(f"{'='*70}")
        
        csv_reader.stop()
        motion_detector.stop()
        
        # 显示最终统计
        final_progress = csv_reader.get_progress()
        final_stats = motion_detector.get_statistics()
        
        print(f"\n📊 Final Statistics:")
        print(f"  ✅ Total rows processed: {final_progress['processed_rows']}")
        print(f"  ✅ Final motion state: {final_stats['current_state']}")
        print(f"  ✅ Remaining queue items: {final_stats['queue_size']}")
        
        print(f"\n{'='*70}")
        print(f"✅ Program terminated successfully!")
        print(f"{'='*70}\n")


if __name__ == "__main__":
    main()
