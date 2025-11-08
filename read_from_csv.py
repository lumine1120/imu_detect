# coding:UTF-8
"""
CSV数据读取器
CSV Data Reader

从CSV文件读取加速度数据并放入队列
Read acceleration data from CSV file and put into queue
"""

import csv
import queue
import threading
import time


class CSVDataReader:
    """CSV数据读取器类 CSV Data Reader Class"""
    
    def __init__(self, csv_file_path, acc_queue, delay=0.1):
        """
        初始化CSV数据读取器
        
        参数:
            csv_file_path: CSV文件路径
            acc_queue: 加速度数据队列
            delay: 读取每行数据的延迟时间(秒)，模拟实时数据流
        """
        self.csv_file_path = csv_file_path
        self.acc_queue = acc_queue
        self.delay = delay
        
        # 读取线程
        self.read_thread = None
        self.is_running = False
        
        # 数据统计
        self.total_rows = 0
        self.processed_rows = 0
        
        # 记录第一行的时间戳（用于计算相对时间）
        self.first_timestamp = None
        
    def start(self):
        """启动CSV数据读取 Start CSV data reading"""
        if not self.is_running:
            self.is_running = True
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()
            print(f"CSV Data Reader started: {self.csv_file_path}")
    
    def stop(self):
        """停止CSV数据读取 Stop CSV data reading"""
        if self.is_running:
            self.is_running = False
            if self.read_thread:
                self.read_thread.join(timeout=2)
            print("CSV Data Reader stopped.")
    
    def _read_loop(self):
        """
        读取循环（在独立线程中运行）
        Read loop (runs in separate thread)
        """
        try:
            # 尝试多种编码方式打开文件
            encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig', 'latin1']
            file_opened = False
            last_error = None
            
            for encoding in encodings:
                try:
                    file = open(self.csv_file_path, 'r', encoding=encoding)
                    file_opened = True
                    print(f"✅ Successfully opened file with encoding: {encoding}")
                    break
                except UnicodeDecodeError as e:
                    last_error = e
                    continue
            
            if not file_opened:
                print(f"❌ Error: Could not open file with any encoding. Last error: {last_error}")
                return
            
            with file:
                csv_reader = csv.reader(file)
                
                # 跳过标题行
                header = next(csv_reader)
                print(f"CSV Header: {header}")
                print(f"Reading acceleration data from columns: AccX(col 4), AccY(col 5), AccZ(col 6)")
                print("-" * 70)
                
                row_count = 0
                
                for row in csv_reader:
                    if not self.is_running:
                        break
                    
                    try:
                        # CSV列索引从0开始，第1列是时间，第4,5,6列对应索引3,4,5
                        timestamp = row[0]  # 第1列 - 时间戳
                        acc_x = float(row[3])  # 第4列
                        acc_y = float(row[4])  # 第5列
                        acc_z = float(row[5])  # 第6列
                        
                        # 记录第一行的时间戳
                        if self.first_timestamp is None:
                            self.first_timestamp = timestamp
                            relative_time = 0.0
                        else:
                            # 计算相对时间（假设时间戳格式可以比较）
                            # 这里简单使用行数 * 0.01秒来计算相对时间（100Hz数据率）
                            relative_time = row_count * 0.01
                        
                        # 构造数据字典并放入队列
                        acc_data = {
                            'Timestamp': timestamp,
                            'RelativeTime': relative_time,
                            'AccX': acc_x,
                            'AccY': acc_y,
                            'AccZ': acc_z
                        }
                        
                        self.acc_queue.put(acc_data)
                        
                        row_count += 1
                        self.processed_rows = row_count
                        
                        # 每处理10行显示一次进度
                        if row_count % 10 == 0:
                            print(f"Processed {row_count} rows... Latest: AccX={acc_x:.3f}, AccY={acc_y:.3f}, AccZ={acc_z:.3f}")
                        
                        # 延迟，模拟实时数据流
                        time.sleep(self.delay)
                        
                    except (ValueError, IndexError) as e:
                        print(f"Error parsing row {row_count + 1}: {e}")
                        continue
                
                self.total_rows = row_count
                print(f"\n✅ CSV reading completed! Total rows processed: {self.total_rows}")
                
        except FileNotFoundError:
            print(f"❌ Error: File not found - {self.csv_file_path}")
        except Exception as e:
            print(f"❌ Error reading CSV file: {e}")
        finally:
            self.is_running = False
    
    def get_progress(self):
        """
        获取读取进度
        Get reading progress
        """
        return {
            'processed_rows': self.processed_rows,
            'total_rows': self.total_rows,
            'is_running': self.is_running
        }


# 测试代码 Test code
if __name__ == "__main__":
    # 创建队列
    test_queue = queue.Queue()
    
    # 创建CSV读取器
    csv_file = r"D:\soft\Witmotion(V2025.10.22.0)\Record\2025-10-29\15-18-01-632-data3\data_3.csv"
    reader = CSVDataReader(csv_file, test_queue, delay=0.1)
    
    # 启动读取
    reader.start()
    
    # 模拟消费数据
    print("\n--- Reading data from queue ---")
    try:
        while reader.is_running or not test_queue.empty():
            try:
                data = test_queue.get(timeout=1)
                print(f"Got data: {data}")
            except queue.Empty:
                continue
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    reader.stop()
    print(f"\nFinal progress: {reader.get_progress()}")
