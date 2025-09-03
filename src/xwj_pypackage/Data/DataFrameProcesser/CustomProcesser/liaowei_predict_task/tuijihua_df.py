import bisect
import pandas as pd
import numpy as np
from datetime import timedelta
def count_coke_pushes(df, window, step):
    # 处理空输入
    if df.empty:
        return pd.DataFrame(columns=['timestamp', 'count'])
    
    # 确保时间列是datetime类型并排序
    times = pd.to_datetime(df['jihuatuijiao_time']).sort_values().reset_index(drop=True)
    min_time = times.iloc[0]
    max_time = times.iloc[-1]
    
    # 生成窗口结束时间序列
    start_end = min_time + window
    end_end = max_time + window
    # 扩展边界确保覆盖末尾
    end_times = pd.date_range(
        start=start_end,
        end=end_end + step,  # 多扩展一个步长
        freq=step
    )
    # 过滤超界的结束点
    end_times = end_times[end_times <= end_end]
    
    # 转换为列表供二分查找
    times_list = times.tolist()
    
    # 结果存储
    results = []
    
    for end in end_times:
        start_bound = end - window  # 窗口起始时间
        
        # 左边界: 第一个≥start_bound的位置
        left_idx = bisect.bisect_left(times_list, start_bound)
        # 右边界: 第一个≥end的位置
        right_idx = bisect.bisect_left(times_list, end)
        
        count = right_idx - left_idx  # 窗口内事件数
        results.append({'timestamp': end, 'count': count})
    
    return pd.DataFrame(results)

def tuijiao_time_2_event(tjjh_df):
    push_coke_df=count_coke_pushes(tjjh_df,window=timedelta(seconds=1),step=timedelta(seconds=1))
    return push_coke_df  