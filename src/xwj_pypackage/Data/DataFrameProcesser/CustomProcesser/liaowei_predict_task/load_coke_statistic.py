from xwj_pypackage.Data.DataFrameProcesser.dataframe import detect_and_split_jumps,detect_timestamp_jumps,split_dataframe,visualize_timestamp_jumps
from datetime import datetime,timedelta
import pandas as pd
from typing import List, Tuple, Optional


def build_dataframe(other_history_df,tishengji_df,verbose=False):
    other_history_df,tishengji_df=forward_process(other_history_df,tishengji_df)
    df_list=get_df_list(other_history_df,tishengji_df,verbose=verbose)
    for i , segment in enumerate(df_list):
        segment['segment_id']=i
    cat_df=pd.concat(df_list,axis=0)
    return cat_df


def get_df_list(other_history_df,tishengji_df,verbose=False):
    other_history_useful_segments,tishengji_useful_segments,useful_time_zone=split_into_segment_by_time_jump(tishengji_df=tishengji_df,other_history_df=other_history_df,verbose=verbose)
    df_list=[]
    for i,(other_history_segement,tishengji_segment) in enumerate(zip(other_history_useful_segments,tishengji_useful_segments)):
        temp_df_list=process_coke_data(tishengji_df=tishengji_segment,other_history_df=other_history_segement)
        df_list.extend(temp_df_list)
    return df_list

def forward_process(other_history_df,tishengji_df):
    tishengji_df.timestamp=pd.to_datetime(tishengji_df.timestamp)

    other_history_df.dropna(axis=0,subset=['zhenfu'],inplace=True)
    other_history_df.timestamp=pd.to_datetime(other_history_df.timestamp)
    other_history_df.liaowei=other_history_df.liaowei.astype(float)
    other_history_df.zhenfu=other_history_df.zhenfu.astype(int)
    other_history_useful_segments,tishengji_useful_segments,useful_time_zone=split_into_segment_by_time_jump(tishengji_df=tishengji_df,other_history_df=other_history_df)
    return other_history_df,tishengji_df
####################################################################################
# 分割不连续的时间段
####################################################################################
def split_into_segment_by_time_jump(other_history_df,tishengji_df,verbose=False):
    other_history_useful_segments=get_useful_segments(other_history_df,verbose=verbose)
    tishengji_useful_segments=get_useful_segments(tishengji_df,verbose=verbose)
    
    tishengji_timezone_list=get_segments_zone_list(tishengji_useful_segments)
    other_history_timezone_list=get_segments_zone_list(other_history_useful_segments)

    intersections_time=find_time_intersections(tishengji_timezone_list,other_history_timezone_list)
    useful_time_zone=[time_zone for time_zone in intersections_time if time_zone[1]-time_zone[0]>timedelta(hours=10)]

    other_history_useful_segments=get_segment_by_zone_list(other_history_df,useful_time_zone)
    tishengji_useful_segments=get_segment_by_zone_list(tishengji_df,useful_time_zone)
    return other_history_useful_segments,tishengji_useful_segments,useful_time_zone


def get_useful_segments(df,jump_threshold=3*60,verbose=False):
    marked_df, jump_events, segments, zone_list=detect_and_split_jumps(df,jump_threshold=3*60)
    if verbose:
        visualize_timestamp_jumps(marked_df,value_col='timestamp')
    useful_segments=[]
    for segment in segments:
        segment.timestamp=pd.to_datetime(segment.timestamp)
        delta_t=segment.iloc[-1].timestamp-segment.iloc[0].timestamp
        if delta_t<timedelta(hours=10):
            if verbose:
                print(delta_t)
        else:
            useful_segments.append(segment)
    return useful_segments
def get_segments_zone_list(segments,time_column='timestamp'):
    time_zone_list=[]
    for segment in segments:
        segment[time_column]=pd.to_datetime(segment[time_column])
        start_time=segment.iloc[0][time_column]
        end_time=segment.iloc[-1][time_column]
        time_zone_list.append([start_time,end_time])
    return time_zone_list
def find_time_intersections(list1, list2):
    """
    计算两个时间段列表的交集
    
    参数:
    list1: 第一个时间段列表，格式为 [[start1, end1], [start2, end2], ...]
    list2: 第二个时间段列表，格式同上
    
    返回:
    交集时间段列表，格式为 [[交集起始时间, 交集终止时间], ...]
    """
    intersections = []
    
    # 遍历所有时间段组合
    for seg1 in list1:
        start1, end1 = seg1
        for seg2 in list2:
            start2, end2 = seg2
            
            # 计算当前时间段对的交集
            latest_start = max(start1, start2)
            earliest_end = min(end1, end2)
            
            # 检查是否有有效交集
            if latest_start < earliest_end:
                intersections.append([latest_start, earliest_end])
    
    # 合并重叠的交集时间段
    if not intersections:
        return []
    
    intersections.sort(key=lambda x: x[0])
    merged = [intersections[0]]
    
    for current in intersections[1:]:
        last = merged[-1]
        if current[0] <= last[1]:
            last[1] = max(last[1], current[1])
        else:
            merged.append(current)
    
    return merged

def get_segment_by_zone_list(df, zone_list, value_column='timestamp'):
    # 预先转换时间戳列
    if not pd.api.types.is_datetime64_any_dtype(df[value_column]):
        df = df.copy()
        df[value_column] = pd.to_datetime(df[value_column])
    
    # 使用列表推导式
    return [df.loc[(df[value_column] >= start) & (df[value_column] <= end)] 
            for start, end in zone_list]
####################################################################################
# 计算装焦料统计信息
####################################################################################
def process_coke_data(tishengji_df: pd.DataFrame, other_history_df: pd.DataFrame) -> List[pd.DataFrame]:
    """
    处理提升机和历史数据，计算装焦事件间的料位统计信息
    
    参数:
        tishengji_df: 提升机数据DataFrame
        other_history_df: 历史数据DataFrame
        
    返回:
        包含料位统计信息的DataFrame列表（每个子表一个）
    """
    # 1. 数据清理：分割异常事件
    sub_tables = clean_and_split_tishengji(tishengji_df)
    
    # 2. 对每个子表处理
    result_dfs = []
    for sub_table in sub_tables:
        # 获取装焦事件时间点
        event_time_list = extract_coke_events(sub_table)
        
        # 计算装焦事件间的料位统计信息
        if len(event_time_list) > 1:  # 至少需要2个事件才能形成区间
            liaowei_info_df = calculate_intervals_stats(event_time_list, other_history_df)
            result_dfs.append(liaowei_info_df)
    
    return result_dfs

def clean_and_split_tishengji(tishengji_df: pd.DataFrame, 
                              max_event_duration: timedelta = timedelta(minutes=1)) -> List[pd.DataFrame]:
    """
    清理并分割提升机数据，处理异常装焦事件
    
    参数:
        tishengji_df: 提升机数据DataFrame
        max_event_duration: 最大允许的装焦事件持续时间
        
    返回:
        分割后的子表列表
    """
    # 按时间排序确保顺序处理
    tishengji_df = tishengji_df.sort_values('timestamp').reset_index(drop=True)
    
    # 识别装焦事件（连续的true状态）
    events = []
    current_event = None
    
    for _, row in tishengji_df.iterrows():
        state = row['load_coke_1']
        timestamp = row['timestamp']
        
        if state == 'true':
            if current_event is None:  # 新事件开始
                current_event = {'start': timestamp, 'end': timestamp}
            else:  # 事件继续
                current_event['end'] = timestamp
        else:
            if current_event is not None:  # 事件结束
                events.append(current_event)
                current_event = None
    
    # 添加最后一个事件（如果有）
    if current_event is not None:
        events.append(current_event)
    
    # 分割异常事件
    sub_tables = []
    current_sub_table = []
    last_valid_time = None
    
    for event in events:
        duration = event['end'] - event['start']
        
        if duration > max_event_duration:
            # 异常事件，分割表
            if current_sub_table:
                sub_tables.append(pd.DataFrame(current_sub_table))
                current_sub_table = []
            last_valid_time = None
        else:
            # 正常事件，添加到当前子表
            if last_valid_time is None:
                # 新子表开始
                current_sub_table = []
            
            # 添加事件开始时间点
            current_sub_table.append({
                'timestamp': event['start'],
                'load_coke_1': 'true'
            })
            
            # 添加事件结束时间点
            current_sub_table.append({
                'timestamp': event['end'],
                'load_coke_1': 'false'
            })
            
            last_valid_time = event['end']
    
    # 添加最后一个子表
    if current_sub_table:
        sub_tables.append(pd.DataFrame(current_sub_table))
    
    return sub_tables

def extract_coke_events(tishengji_df: pd.DataFrame) -> List[datetime]:
    """
    从提升机数据中提取装焦事件时间点
    
    参数:
        tishengji_df: 提升机数据DataFrame
        
    返回:
        装焦事件时间点列表
    """
    events = []
    prev_state = None
    
    # 按时间排序确保顺序处理
    tishengji_df = tishengji_df.sort_values('timestamp')
    
    for _, row in tishengji_df.iterrows():
        current_state = row['load_coke_1']
        timestamp = row['timestamp']
        
        # 检测状态变化：从false变为true
        if prev_state == 'false' and current_state == 'true':
            events.append(timestamp)
        
        prev_state = current_state
    
    return events

def calculate_intervals_stats(
    event_time_list: List[datetime],
    other_history_df: pd.DataFrame
) -> pd.DataFrame:
    """
    计算装焦事件间的料位统计信息
    
    参数:
        event_time_list: 装焦事件时间点列表
        other_history_df: 历史数据DataFrame
        
    返回:
        料位统计信息DataFrame
    """
    results = []
    
    # 按时间排序事件列表
    event_time_list.sort()
    
    for i in range(len(event_time_list) - 1):
        start_time = event_time_list[i]
        end_time = event_time_list[i + 1]
        
        # 获取时间区间内的数据
        mask = (other_history_df['timestamp'] >= start_time) & \
               (other_history_df['timestamp'] < end_time)
        interval_data = other_history_df.loc[mask]
        
        if interval_data.empty:
            continue
        
        # 计算统计信息
        duration = (end_time - start_time).total_seconds() / 3600  # 转换为小时
        liaowei_mean = interval_data['liaowei'].mean()
        liaowei_median = interval_data['liaowei'].median()
        zhenfu_mean = interval_data['zhenfu'].mean()
        zhenfu_max=interval_data['zhenfu'].max()
        zhenfu_min=interval_data['zhenfu'].min()
        paij_l_mean=interval_data['paij_l'].mean()
        paij_l_median=interval_data['paij_l'].median()

        liaowei_start=interval_data.iloc[0]['liaowei']
        liaowei_end=interval_data.iloc[-1]['liaowei']
        liaowe_midpoint=interval_data.iloc[len(interval_data)//2]['liaowei']

        delta_h=liaowei_end-liaowei_start
        up_speed=delta_h/duration

        # 添加到结果
        results.append({
            'start_time': start_time,
            'end_time': end_time,
            'mid_time': start_time + (end_time - start_time) / 2,
            'duration_hours': duration,
            'liaowei_mean': liaowei_mean,
            'liaowei_median': liaowei_median,
            'liaowei_start':liaowei_start,
            'liaowei_end':liaowei_end,
            "liaowe_midpoint":liaowe_midpoint,
            "delta_h":delta_h,
            "up_speed":up_speed,
            'zhenfu_mean': zhenfu_mean,
            "zhenfu_max":zhenfu_max,
            "zhenfu_min":zhenfu_min,
            'paij_l_mean':paij_l_mean,
            "paij_l_median":paij_l_median
        })
    return pd.DataFrame(results)