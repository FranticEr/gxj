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
    使用滑动窗口统计事件频率（只计算有效窗口）
    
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
        包含列['window_start', 'window_end', 'event_count', 'rate_per_hour']的DataFrame
    """
    # 1. 检测装焦事件
    df, event_col = detect_jump_up_events(df, detect_column)
    
    # 2. 提取事件时间戳
    event_times = df.loc[df[event_col] == True, 'timestamp'].sort_values()
    
    # 如果没有事件，返回空DataFrame
    if len(event_times) == 0:
        return pd.DataFrame(columns=['window_start', 'window_end', 'event_count', 'rate_per_hour'])
    
    # 3. 获取时间范围
    min_time = df['timestamp'].min()
    max_time = df['timestamp'].max()
    
    # 4. 生成有效窗口起始时间
    # 只计算窗口起始时间在[min_time, max_time]范围内的窗口
    window_starts = pd.date_range(
        start=min_time, 
        end=max_time,  # 只到最大时间
        freq=step_size
    )
    
    # 跳过没有足够数据的窗口
    if len(window_starts) == 0:
        return pd.DataFrame(columns=['window_start', 'window_end', 'event_count', 'rate_per_hour'])
    
    # 5. 创建窗口结束时间
    window_ends = window_starts + window_size
    
    # 6. 将事件时间转换为NumPy数组
    event_array = event_times.to_numpy()
    
    # 7. 使用二分搜索高效计算每个窗口中的事件数
    start_idx = np.searchsorted(event_array, window_starts, side='left')
    end_idx = np.searchsorted(event_array, window_ends, side='left')
    event_counts = end_idx - start_idx
    
    # 8. 计算小时频率
    window_hours = window_size.total_seconds() / 3600.0
    rates_per_hour = event_counts / window_hours
    
    # 9. 创建结果DataFrame
    result = pd.DataFrame({
        'window_start': window_starts,
        'window_end': window_ends,
        'event_count': event_counts,
        'rate_per_hour': rates_per_hour
    })
    
    # 10. 过滤结束时间超过数据范围的窗口
    # 这些窗口不是完整的，应被排除
    return result[result['window_end'] <= max_time + pd.Timedelta(seconds=1)]  # 添加微小容差