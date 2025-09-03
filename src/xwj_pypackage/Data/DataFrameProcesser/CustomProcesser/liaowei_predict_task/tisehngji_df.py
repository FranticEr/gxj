import pandas as pd
import numpy as np
from datetime import timedelta

def detect_jump_up_events(df, detect_column='load_coke_1'):
    """
    检测装焦事件（从False变为True的上升沿）
    
    参数:
    df : pandas.DataFrame
        包含时间戳(timestamp)和焦罐状态的DataFrame
    detect_column : str (可选)
        包含状态信息的列名
        
    返回:
    pandas.DataFrame
        添加了事件标记列的DataFrame（True表示装焦事件）
    """
    # 确保按时间排序
    df = df.sort_values('timestamp').reset_index(drop=True)
    
    # 创建副本避免修改原始数据
    df = df.copy()
    
    # 检测从False变为True的跳变
    df['prev_state'] = df[detect_column].shift(1)
    df['is_edge'] = (df[detect_column] == True) & (df['prev_state'] == False)
    
    # 处理第一个状态：如果初始为True且没有前值，不算作事件
    if df['prev_state'].isna().any():
        df.loc[0, 'is_edge'] = False
    
    # 创建事件标志列 (保持原列名)
    event_col = f"{detect_column}_event"
    df[event_col] = df['is_edge']
    
    # 清理临时列
    df.drop(columns=['prev_state', 'is_edge'], inplace=True)
    
    return df, event_col

def sliding_window_frequency(df, window_size, step_size, detect_column='load_coke_1'):
    """
    使用滑动窗口统计事件频率（解决拖尾问题）
    
    参数:
    df : pandas.DataFrame
        包含时间戳(timestamp)和状态列的DataFrame
    window_size : datetime.timedelta
        滑动窗口的时间长度
    step_size : datetime.timedelta
        窗口滑动的步长
    detect_column : str (可选)
        包含状态信息的列名
        
    返回:
    pandas.DataFrame
        包含列['window_start', 'window_end', 'actual_duration', 'event_count', 'rate_per_hour']的DataFrame
    """
    # 1. 检测装焦事件
    df, event_col = detect_jump_up_events(df, detect_column)
    
    # 2. 提取事件时间戳
    event_times = df.loc[df[event_col] == True, 'timestamp'].sort_values()
    
    # 如果没有事件，返回空DataFrame
    if len(event_times) == 0:
        return pd.DataFrame(columns=['window_start', 'window_end', 'actual_duration', 
                                    'event_count', 'rate_per_hour'])
    
    # 3. 生成滑动窗口边界
    min_time = df['timestamp'].min()
    max_time = df['timestamp'].max()#<class 'pandas._libs.tslibs.timestamps.Timestamp'>
    
    # 创建窗口起始时间序列 (确保覆盖最大时间)
    window_starts = pd.date_range(
        start=min_time, 
        end=max_time + step_size, 
        freq=step_size
    )
    window_ends = window_starts + window_size
    
    # 4. 将事件时间转换为NumPy数组提升性能
    event_array = event_times.to_numpy()
    
    # 5. 使用二分搜索高效计算每个窗口中的事件数
    
    start_idx = np.searchsorted(event_array, window_starts, side='left')
    end_idx = np.searchsorted(event_array, window_ends, side='left')
    event_counts = end_idx - start_idx
    
    # 6. 计算实际窗口时长 (解决拖尾问题)
    print(type(window_ends),type(max_time))

    actual_end_times = np.minimum(window_ends, max_time)
    actual_durations = np.array([(actual_end - start).total_seconds() / 3600.0
                                for start, actual_end in zip(window_starts, actual_end_times)])
    
    # 7. 计算小时频率 (使用实际时长)
    rates_per_hour = np.zeros_like(event_counts, dtype=float)
    non_zero_duration = actual_durations > 0
    rates_per_hour[non_zero_duration] = event_counts[non_zero_duration] / actual_durations[non_zero_duration]
    
    # 8. 创建结果DataFrame
    result = pd.DataFrame({
        'window_start': window_starts,
        'window_end': window_ends,
        'actual_duration': actual_durations,  # 实际统计时长(小时)
        'event_count': event_counts,
        'rate_per_hour': rates_per_hour
    })
    
    # 9. 移除空窗口 (开始时间晚于数据结束时间)
    result = result[result['window_start'] <= max_time]
    
    # 10. 添加一个标记列，指示是否为完整窗口
    result['is_full_window'] = result['window_end'] <= max_time
    
    return result