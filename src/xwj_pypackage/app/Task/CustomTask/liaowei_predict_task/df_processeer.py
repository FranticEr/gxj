import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from xwj_pypackage.Data.DataFrameProcesser.CustomProcesser.liaowei_predict_task.tisehngji_df import (
    detect_jump_up_events, add_coke_event_count
)

def preprocess_data(other_history_df, tishengji_df):
    """
    数据预处理：复制数据并标准化时间戳
    
    参数:
    - other_history_df: 历史数据DataFrame
    - tishengji_df: 提升机数据DataFrame
    
    返回:
    - 预处理后的历史数据和提升机数据
    """
    # 复制数据避免修改原始数据
    other_history_df = other_history_df.copy()
    tishengji_df = tishengji_df.copy()
    
    # 标准化时间戳
    other_history_df['timestamp'] = pd.to_datetime(other_history_df['timestamp'])
    tishengji_df['timestamp'] = pd.to_datetime(tishengji_df['timestamp'])
    
    return other_history_df, tishengji_df

def process_tishengji_data(tishengji_df):
    """
    处理提升机数据：检测焦炭事件并重采样
    
    参数:
    - tishengji_df: 提升机数据DataFrame
    
    返回:
    - 重采样后的提升机数据
    """
    # 转换布尔值并检测焦炭事件
    tishengji_df=tishengji_df.copy()
    tishengji_df['load_coke_1'] = tishengji_df['load_coke_1'].map({'true': True, 'false': False})
    tishengji_df, event_col = detect_jump_up_events(tishengji_df)
    tishengji_df = add_coke_event_count(tishengji_df, event_col)
    
    # 提升机重采样
    tishengji_df = tishengji_df.set_index('timestamp')
    tishengji_resample_df = tishengji_df['coke_event_count'].resample('1min').max()
    
    return tishengji_resample_df

def process_history_data(other_history_df):
    """
    处理历史数据：类型转换并重采样
    
    参数:
    - other_history_df: 历史数据DataFrame
    
    返回:
    - 重采样后的历史数据
    """
    other_history_df = other_history_df.set_index('timestamp')
    other_history_df['liaowei'] = other_history_df['liaowei'].astype(float)
    other_history_df['zhenfu'] = other_history_df['zhenfu'].astype(float)
    
    # 选择需要的列并重采样
    history_resample_df = other_history_df[['paij_l', 'liaowei', 'zhenfu']].resample('1min').median()
    
    return history_resample_df

