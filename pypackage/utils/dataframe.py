import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from datetime import timedelta
import numpy as np
import numpy as np
from typing import Literal
def get_zone_list(df:pd.DataFrame, window_size=10, hop_size=5):
        """
        Splits the DataFrame into zones based on the window and hop sizes.

        Args:
            df (pd.DataFrame): The DataFrame to be split into zones.

        Returns:
            list: A list of DataFrames, each representing a zone.
        """
        zones = []
        for start in range(0, len(df) - window_size + 1, hop_size):
            end = start + window_size
            zones.append([ start,end])
        # zones.pop()
        return zones
def uniform_df(df):
    scaler = MinMaxScaler()
    df_normalized = pd.DataFrame(scaler.fit_transform(df), columns=df.columns) 
    return df_normalized,scaler

def get_time_zone_list(df,time_column='timestamp',window_size:timedelta=pd.Timedelta(hours=3),hop_size:timedelta=pd.Timedelta(minutes=10),verbose=False):

    # 获取起始时间和结束时间（起始时间截断到分钟精度）
    start_time = df[time_column].min().floor('min')
    max_timestamp = df[time_column].max()

    zones = []
    current_start = start_time

    # 循环直到窗口结束时间超过最大时间戳
    while current_start + window_size <= max_timestamp:
        current_end = current_start + window_size
        zones.append([current_start, current_end])
        
        # 移动窗口起始点
        current_start += hop_size
    if verbose:
        print(f"共生成 {len(zones)} 个时间窗口")
    return zones

def fill_first_group(df,interval:Literal[1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60]=5):
    """
    特殊处理第一组时间戳，分配从60秒递减的秒级时间
    
    参数:
        df (pd.DataFrame): 包含时间戳的DataFrame
        interval (int): 时间间隔（必须是60的因数，默认5秒）
        
    返回:
        pd.DataFrame: 处理后的DataFrame（第一组时间戳已修改）
        
    逻辑说明:
        1. 对第一分钟内的记录分配从60秒开始递减的时间戳
        2. 例如interval=5时，分配的时间序列为：60, 55, 50,...秒
        3. 实际时间不会超过59秒（60秒会自动转为下一分钟的00秒）
    """
    freq=int(60/interval)
    temp=df.groupby('timestamp').get_group(df['timestamp'][0])
    second_list=np.sort(np.linspace(60,0,12+1)[:len(temp)]).astype(int).tolist()
    second_seri= pd.to_timedelta(second_list, unit='s')
    new_t=temp['timestamp']+second_seri
    new_t=pd.to_datetime(new_t)

    df.loc[0:len(temp)-1, 'timestamp_sec'] = pd.to_datetime(new_t)
    return df

def add_secondly_annotation_advanced(df, time_column='timestamp', interval=5):
    """
    高级秒级时间戳标注工具（保留第一组特殊处理）
    
    参数:
        df (pd.DataFrame): 原始数据DataFrame
        time_column (str): 时间列名（默认'timestamp'）
        interval (int): 秒级间隔（默认5秒）
        
    返回:
        pd.DataFrame: 处理后的DataFrame，包含新时间戳
        
    功能说明:
        1. 基础处理：为每分钟内的记录分配递增的秒级时间戳
        2. 特殊处理：对第一组时间戳使用fill_first_group的特殊分配方式
        3. 间隔要求：必须是60的因数（1,2,3,4,5,6,10,12,15,20,30,60）
        
    使用示例:
        >>> df = pd.DataFrame({'timestamp': pd.date_range('2023-01-01', periods=120, freq='30s')})
        >>> processed_df = add_secondly_annotation_advanced(df, interval=5)
        >>> print(processed_df.head())
    """
    df = df.copy()
    df[time_column] = pd.to_datetime(df[time_column])
    
    # 按分钟分组，为每组添加秒级时间戳
    df['minute'] = df[time_column].dt.strftime('%Y-%m-%d %H:%M')
    df['sec_in_minute'] = df.groupby('minute').cumcount() * interval
    df['timestamp_sec'] = df[time_column] + pd.to_timedelta(df['sec_in_minute'], unit='s')
    df[time_column]=df['timestamp_sec']
    df=fill_first_group(df)
    df = df.drop(['minute', 'sec_in_minute','timestamp_sec'], axis=1)
    return df