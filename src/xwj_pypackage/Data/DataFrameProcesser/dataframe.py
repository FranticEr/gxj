import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle
from datetime import timedelta
from pathlib import Path
from glob import glob
from typing import Literal
######################################################
# 1. 数据库对应表
# 2. 合并切换列
# 3. 按数据缺失点分割数据表：模块 1，模块 2
# 4. 模块 3 没有用
######################################################

######################################################
# split by group
######################################################
def split_2_list_by_group(df:pd.DataFrame,columns:str|list,drop_pass_index=False):
    df_list=[group.reset_index(drop=drop_pass_index) for _,group in df.groupby(columns) ]
    return df_list

def split_2_dict_by_group(df:pd.DataFrame,columns:str|list,drop_pass_index=False):
    df_dict={label:group.reset_index(drop=drop_pass_index) for label,group in df.groupby(columns) }
    return df_dict

######################################################
# 降采样
######################################################
# def resample_df(df:pd.DataFrame,
#                 timestamp_column,rule:str,
#                 mode:Literal['mean','max','min']='mean'):
#     df=df.copy()
#     df[timestamp_column]=pd.to_datetime(timestamp_column)
#     df=df.set_index(timestamp_column)
#     df=df.resample(rule)
#     if mode=='max':
#         df=df.max()
#         df=df.reset_index()
#         return df
    
#     elif mode=='mean':
#         df=df.mean()
#         df=df.reset_index()
#         return df

#     elif mode=='min':
#         df=df.min()
#         df=df.reset_index()
#         return df

        
######################################################
# 数据库表和verbose name对应表
######################################################
class ColumnsPairsExcel:
    def __init__(self,excel_path):
        self.excel_path=excel_path
        self.excel=pd.ExcelFile(excel_path)
        self.sheet_names=self.excel.sheet_names

    def __getitem__(self,sheet_name):
        self.df=pd.read_excel(self.excel,sheet_name=sheet_name)
        return self.df
    
    def get_db_columns_from_verbose_columns(self,verbose_columns:list):
        add_columns_pair=pd.read_excel(self.excel,'GxjAdd')
        tishengji_columns_pair=pd.read_excel(self.excel,'GxjTishengji')
        all_pairs=pd.concat([add_columns_pair,tishengji_columns_pair],axis=0)
        db_columns=all_pairs[all_pairs['verbose_name'].isin(verbose_columns)]
        db_columns=db_columns['db_column'].tolist()
        return db_columns

######################################################
# 合并相互切换的列
# 排焦温度，排焦量
######################################################
# 有待优化
def merge_swich_data(
    data_1: pd.Series,
    data_2: pd.Series,
    threshold: float = 40,
    window_size: int = 5,          # 低置信度区域扩展窗口大小
    edge_buffer: int = 2,          # 边缘扩展缓冲区大小
    smooth_window1: int = 3,       # 第一次滑动平均窗口
    smooth_window2: int = 5,       # 第二次滑动平均窗口
    visualize: bool = True         # 是否可视化结果
) -> pd.Series:
    """
    拼接两个传送带的温度数据，根据阈值分类处理不同区域：
    - 同时不小于阈值：取平均值
    - 一个高于一个低于：取较高值
    - 同时低于阈值：基于周围高置信度区域的滑动平均填充
    
    参数:
        data_1 (pd.Series): 传送带1的温度数据（时间序列）
        data_2 (pd.Series): 传送带2的温度数据（时间序列）
        threshold (float): 温度阈值（默认40）
        window_size (int): 低置信度区域扩展窗口大小（默认5）
        edge_buffer (int): 边缘扩展缓冲区大小（默认2）
        smooth_window1 (int): 第一次滑动平均窗口（默认3）
        smooth_window2 (int): 第二次滑动平均窗口（默认5）
        visualize (bool): 是否可视化拼接结果（默认True）
    
    返回:
        pd.Series: 拼接后的温度序列
    """
    # --------------------------
    # 步骤1：数据预处理与掩码定义
    # --------------------------
    # 确保输入数据为Series类型（避免DataFrame列直接传入）
    data_1 = pd.Series(data_1)
    data_2 = pd.Series(data_2)
    
    # 定义基础掩码（是否小于阈值）
    mask_1 = data_1 < threshold
    mask_2 = data_2 < threshold
    
    # 分类掩码
    cross_mask_below = mask_1 & mask_2          # 同时小于阈值（需滑动平均填充）
    cross_mask_above = ~mask_1 & ~mask_2        # 同时不小于阈值（取平均）
    cross_mask_one_high = (mask_1 & ~mask_2) | (~mask_1 & mask_2)  # 一高一低取高值
    
    # 初始化结果序列（与输入数据同索引）
    result = pd.Series(index=data_1.index, dtype='float64')
    
    # --------------------------
    # 步骤2：填充高置信度区域
    # --------------------------
    # 情况1：同时不小于阈值 → 取平均
    result.loc[cross_mask_above] = (data_1.loc[cross_mask_above] + data_2.loc[cross_mask_above]) / 2
    
    # 情况2：一高一低 → 取较高值
    result.loc[cross_mask_one_high] = np.maximum(data_1.loc[cross_mask_one_high], data_2.loc[cross_mask_one_high])
    
    # --------------------------
    # 步骤3：滑动平均填充低置信度区域
    # --------------------------
    mask_below = cross_mask_below  # 低置信度区域掩码
    if mask_below.any():
        # 获取低置信度区域的索引（按时间排序）
        below_index = result[mask_below].index
        
        # 遍历每个低置信度位置，用周围高置信度数据填充
        for idx in below_index:
            # 确定窗口左右边界（扩展至周围高置信度区域）
            left_bound = max(idx - edge_buffer, result.index[0])  # 左边界不早于数据起点
            right_bound = min(idx + edge_buffer, result.index[-1])  # 右边界不晚于数据终点
            
            # 提取窗口内的所有数据（含低置信度和已填充的高置信度区域）
            window_data = result.loc[left_bound:right_bound]
            
            # 过滤掉窗口内的NaN（仅保留有效高置信度数据）
            valid_data = window_data.dropna()
            
            # 若窗口内有有效数据，执行两次滑动平均
            if not valid_data.empty:
                # 第一次滑动平均（小窗口平滑局部波动）
                smooth1 = valid_data.rolling(window=smooth_window1, min_periods=1).mean()
                
                # 第二次滑动平均（大窗口进一步降噪）
                smooth2 = smooth1.rolling(window=smooth_window2, min_periods=1).mean()
                
                # 取最终平滑值（窗口内最后一次计算结果）
                result.loc[idx] = smooth2.iloc[-1]
    
    # --------------------------
    # 步骤4：可视化结果（可选）
    # --------------------------
    if visualize:
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 指定默认字体为黑体（Windows）
        plt.rcParams['axes.unicode_minus'] = False    # 解决负号显示异常
        plt.figure(figsize=(14, 7))
        plt.plot(data_1, label=f'传送带1原始温度（阈值{threshold}）', alpha=0.4, color='blue')
        plt.plot(data_2, label=f'传送带2原始温度（阈值{threshold}）', alpha=0.4, color='green')
        plt.plot(result, label='拼接后温度', color='red', linewidth=2, linestyle='--')
        
        # 标注不同区域的颜色块（可选增强）
        # （此处可添加矩形框标注高置信度/低置信度区域，需额外计算边界）
        
        plt.title('传送带温度拼接结果（分类处理+滑动平均填充）', fontsize=14)
        plt.xlabel('时间', fontsize=12)
        plt.ylabel('温度', fontsize=12)
        plt.legend(fontsize=10)
        plt.grid(alpha=0.2)
        plt.tight_layout()
        plt.show()
    
    return result
# --------------------------
# 使用示例
# --------------------------
# 假设add_df是包含两个传送带温度数据的DataFrame
# merged_temp = merge_conveyor_temperatures(
#     data_1=add_df['GXJ_A047'],
#     data_2=add_df['GXJ_A048'],
#     threshold=40,          # 温度阈值
#     window_size=5,         # 低置信度扩展窗口
#     edge_buffer=2,         # 边缘缓冲区
#     smooth_window1=3,      # 第一次滑动平均窗口
#     smooth_window2=5,      # 第二次滑动平均窗口
#     visualize=True         # 显示可视化结果
# )


def timestampe_index_df(df: pd.DataFrame, timestamp_column: str = 'timestamp') -> pd.DataFrame:
    """
    将DataFrame的时间戳列设置为索引
    
    该函数将指定的时间戳列转换为datetime类型，并将其设置为DataFrame的索引，
    同时保持原始DataFrame不变（创建副本）。
    
    参数:
    :param df: 输入的DataFrame
    :param timestamp_column: 时间戳列名，默认为'timestamp'
    
    返回:
    :return: 新的DataFrame，时间戳列已设置为索引
    
    示例:
    >>> df = pd.DataFrame({
    ...     'timestamp': ['2023-01-01 10:00:00', '2023-01-01 10:05:00'],
    ...     'value': [10, 20]
    ... })
    >>> indexed_df = timestampe_index_df(df)
    >>> print(indexed_df.index)
    DatetimeIndex(['2023-01-01 10:00:00', '2023-01-01 10:05:00'], 
                  dtype='datetime64[ns]', name='timestamp', freq=None)
    """
    # 创建副本避免修改原始数据
    new_df = df.copy()
    
    # 确保时间戳为datetime类型
    new_df[timestamp_column] = pd.to_datetime(new_df[timestamp_column])
    
    # 设置时间戳为索引
    new_df = new_df.set_index(timestamp_column)
    
    return new_df

############################################################
# 模块 1 
# 1. 降采样数据
# 2. 由于数据存在缺失，导致数据质量下降，按照缺失点的位置将数据分割
#   1. 先对数据将采样 resample_df
#   2. 清理降采样引起新增空数据 clean_resampled_data_with_time
#   3. 数据分割 ： 模块2 ：detect_and_split_jumps
############################################################



# def resample_df(df: pd.DataFrame, timestamp_column: str = 'timestamp', rule: str = '1min') -> pd.DataFrame:
#     """
#     对时间序列数据进行重采样
    
#     该函数首先将指定的时间戳列设置为索引，然后按给定的频率进行重采样，
#     计算每个时间段内数据的平均值。
    
#     参数:
#     :param df: 输入的DataFrame
#     :param timestamp_column: 时间戳列名，默认为'timestamp'
#     :param rule: 重采样频率，默认为'1min'（1分钟）
#                 支持所有Pandas偏移别名：
#                 - 's': 秒
#                 - 'T'或'min': 分钟
#                 - 'H': 小时
#                 - 'D': 天
#                 - 'W': 周
#                 - 'M': 月末
#                 - 'Q': 季度末
#                 - 'A'或'Y': 年末
    
#     返回:
#     :return: 重采样后的DataFrame
    
#     示例:
#     >>> df = pd.DataFrame({
#     ...     'timestamp': pd.date_range(start='2023-01-01 10:00:00', periods=5, freq='15s'),
#     ...     'value': [10, 20, 30, 40, 50]
#     ... })
#     >>> resampled = resample_df(df, rule='1min')
#     >>> print(resampled)
#                          value
#     timestamp                  
#     2023-01-01 10:00:00   30.0  # 10:00:00-10:00:59的平均值
#     2023-01-01 10:01:00   50.0  # 10:01:00-10:01:14的平均值
#     """
#     # 设置时间戳索引
#     df_indexed = timestampe_index_df(df, timestamp_column=timestamp_column)
    
#     # 执行重采样（计算平均值）
#     resampled_df = df_indexed.resample(rule).mean()
    
#     return resampled_df

def drop_object_column_excpet(df,except_column=[]):
    df=df.copy()
    df_exp=df[except_column].copy()
    df=df.select_dtypes(exclude='object')
    df[except_column]=df_exp
    return df

def resample_df(df:pd.DataFrame,
                timestamp_column:str='timestamp',rule:str='1min',
                mode:Literal['mean','max','min']='mean'):
    """
    对时间序列数据进行重采样
    
    该函数首先将指定的时间戳列设置为索引，然后按给定的频率进行重采样，
    计算每个时间段内数据的平均值。
    
    参数:
    :param df: 输入的DataFrame
    :param timestamp_column: 时间戳列名，默认为'timestamp'
    :param rule: 重采样频率，默认为'1min'（1分钟）
                支持所有Pandas偏移别名：
                - 's': 秒
                - 'T'或'min': 分钟
                - 'H': 小时
                - 'D': 天
                - 'W': 周
                - 'M': 月末
                - 'Q': 季度末
                - 'A'或'Y': 年末
    
    返回:
    :return: 重采样后的DataFrame
    
    示例:
    >>> df = pd.DataFrame({
    ...     'timestamp': pd.date_range(start='2023-01-01 10:00:00', periods=5, freq='15s'),
    ...     'value': [10, 20, 30, 40, 50]
    ... })
    >>> resampled = resample_df(df, rule='1min')
    >>> print(resampled)
                         value
    timestamp                  
    2023-01-01 10:00:00   30.0  # 10:00:00-10:00:59的平均值
    2023-01-01 10:01:00   50.0  # 10:01:00-10:01:14的平均值
    """
    df=df.copy()
    df[timestamp_column]=pd.to_datetime(df[timestamp_column])
    df=df.set_index(timestamp_column)
    if mode=='max':
        df=df.resample(rule).max()
        df=df.reset_index()
        return df
    
    elif mode=='mean':
        df=df.resample(rule).mean()
        df=df.reset_index()
        return df

    elif mode=='min':
        df=df.resample(rule).min()
        df=df.reset_index()
        return df


def clean_resampled_data_with_time(resampled_df, time_col='timestamp', min_valid_columns=1):
    """
    由于pandas resample 方法会添加原来没有的行，其内容为Nan
    所以需要清除这些行

    考虑时间连续性的重采样数据处理方法
    
    参数:
    :param resampled_df: 重采样后的DataFrame
    :param time_col: 时间列名（默认为'timestamp'）
    :param min_valid_columns: 至少需要多少列非NaN值
    
    返回:
    :return: 处理后的DataFrame
    """
    # 确保时间列存在
    if time_col not in resampled_df.columns:
        raise ValueError(f"时间列 '{time_col}' 不存在")
    
    # 创建副本并排序
    df = resampled_df.copy()
    df = df.sort_values(time_col)
    
    # 计算每行非NaN值的数量
    valid_counts = df.drop(columns=[time_col]).notnull().sum(axis=1)
    
    # 保留满足条件的行
    clean_df = df[valid_counts >= min_valid_columns]
    return clean_df
def resample_and_clean_df(df:pd.DataFrame,
                timestamp_column,rule:str,
                mode:Literal['mean','max','min']='mean',min_valid_columns=40):
    resampled_df=resample_df(df=df,timestamp_column=timestamp_column,rule=rule,mode=mode)
    cleaned_df=clean_resampled_data_with_time(resampled_df=resampled_df,time_col=timestamp_column,min_valid_columns=min_valid_columns)
    return cleaned_df
    
def process_raw_df(df):
    '''
    单表处理
    '''
    # 下采样
    df_resampled=resample_df(df)
    df_resampled = df_resampled.reset_index()
    df_cleaned=clean_resampled_data_with_time(df_resampled)
    # 标记,分段    
    marked_df, jump_events, segments, zone_list=detect_and_split_jumps(df_cleaned,jump_threshold=61)
    return marked_df, jump_events, segments, zone_list

def process_and_merge_raw_df(df_1,df_2,
                             min_valid_columns=4,
                             rule='1min',
                             timestamp_column='timestamp'
                             ,verbose=False,
                             df_1_process_fun=None,
                             df_2_process_fun=None,
                             merged_process_fun=None):
    """
    双表处理
    """
    if df_1_process_fun is not None:
        df_1=df_1_process_fun(df_1)
    if df_2_process_fun is not None:
        df_2=df_2_process_fun(df_2)
    # 下采样

    df_1_resampled=resample_df(df_1,timestamp_column=timestamp_column,rule=rule)
    df_2_resampled=resample_df(df_2,timestamp_column=timestamp_column,rule=rule)

    df_1_resampled = df_1_resampled.reset_index()
    df_2_resampled = df_2_resampled.reset_index()
    
    # merged_df=pd.merge(df_1_resampled,df_2_resampled,on=timestamp_column,suffixes=('',"_drop"))
    merged_df=pd.merge(df_1_resampled, df_2_resampled, on='timestamp', suffixes=('', '_drop'))
    merged_df=merged_df.drop(columns=[col for col in merged_df.columns if col.endswith('_drop')])
    if merged_process_fun is not None:
        merged_df=merged_process_fun(merged_df)

    # 标记,分段    
    df_cleaned=clean_resampled_data_with_time(merged_df,time_col=timestamp_column,min_valid_columns=min_valid_columns)
    marked_df, jump_events, segments, zone_list=detect_and_split_jumps(df_cleaned,jump_threshold=61,time_col=timestamp_column,verbose=verbose)
    return marked_df, jump_events, segments, zone_list

############################################################
# 模块1 结束
############################################################



############################################################
# 模块 2
# 由于数据存在缺失，导致数据质量下降，按照缺失点的位置将数据分割
# 1. 检查异常点：detect_timestamp_jumps
# 2. 分割数据：split_dataframe
# 3. 综合上述步骤： detect_and_split_jumps
# 4. 可视化结果：visualize_timestamp_jumps
############################################################
def detect_timestamp_jumps(df, time_col='timestamp', threshold_sec=5.5):
    """
    检测时间戳跳变点并标记分段ID
    
    参数:
    :param df: 包含时间戳的DataFrame
    :param time_col: 时间戳列名
    :param threshold_sec: 异常间隔阈值（秒）
    
    返回:
    :return: (包含跳变标记和分段ID的DataFrame, 包含跳变点和间隔信息的DataFrame)
    """
    # 创建副本避免修改原始数据
    result_df = df.copy()
    
    # 确保时间戳为datetime类型
    result_df[time_col] = pd.to_datetime(result_df[time_col])
    
    # 按时间排序
    result_df = result_df.sort_values(time_col).reset_index(drop=True)
    
    # 添加原始行索引
    result_df['original_index'] = result_df.index
    
    # 计算时间差（秒）
    time_diffs = result_df[time_col].diff().dt.total_seconds()
    
    # 识别跳变点（时间差超过阈值）
    jump_mask = time_diffs > threshold_sec
    
    # 标记跳变点
    result_df['is_jump'] = jump_mask
    
    # 获取所有跳变点索引
    jump_indices = np.where(jump_mask)[0]
    
    # 创建跳变事件DF
    if len(jump_indices) > 0:
        # 计算前一行索引
        prev_indices = jump_indices - 1
        prev_indices = prev_indices[prev_indices >= 0]
        
        # 创建跳变事件DF
        jump_events = pd.DataFrame({
            'jump_index': result_df.loc[jump_indices, 'original_index'].values,
            'jump_timestamp': result_df.loc[jump_indices, time_col].values,
            'prev_index': result_df.loc[prev_indices, 'original_index'].values,
            'prev_timestamp': result_df.loc[prev_indices, time_col].values,
            'gap_duration': time_diffs.loc[jump_indices].values
        })
    else:
        jump_events = pd.DataFrame(columns=[
            'jump_index', 'jump_timestamp', 
            'prev_index', 'prev_timestamp', 
            'gap_duration'
        ])
    
    # 添加分段ID
    if len(jump_indices) == 0:
        # 没有跳变点，整个数据是一个片段
        result_df['segment_id'] = 0
    else:
        # 设置分割点
        split_points = [0] + jump_indices.tolist() + [len(result_df)]
        
        # 初始化分段ID
        result_df['segment_id'] = -1
        
        # 为每个分段分配ID
        segment_id = 0
        for i in range(1, len(split_points)):
            start_idx = split_points[i-1]
            end_idx = split_points[i] - 1
            
            if start_idx <= end_idx:
                result_df.loc[start_idx:end_idx, 'segment_id'] = segment_id
                segment_id += 1
    
    # 清理临时列
    # result_df.drop('original_index', axis=1, inplace=True)
    
    return result_df, jump_events


def split_dataframe(df, group_col='segment_id'):
    segments = []
    zone_list = []
    
    # 使用groupby代替循环 O(n)
    grouped = df.groupby(group_col)
    
    for seg_id, group in grouped:
        seg = group.copy()
        seg.reset_index(drop=True, inplace=True)
        segments.append(seg)
        zone_list.append([group.index.min(), group.index.max()])
    
    return segments, zone_list
def detect_and_split_jumps(df, time_col='timestamp', jump_threshold=10, verbose=False):
    """
    检测时间戳跳变点并将DataFrame分割成多个连续片段
    
    :param df: 输入的DataFrame
    :param time_col: 时间戳列名
    :param jump_threshold: 跳变检测阈值（秒）
    :param verbose: 是否打印分段详细信息
    
    返回:
    :return: (
        marked_df: 标记了跳变点和分段的完整DataFrame,
        jump_events: 跳变事件DataFrame,
        segments: 分割后的连续片段列表,
        zone_list: 每个片段的起止索引列表
    )
    """
    # 1. 检测跳变点并标记分段ID
    marked_df, jump_events = detect_timestamp_jumps(
        df, 
        time_col=time_col, 
        threshold_sec=jump_threshold
    )
    
    # 2. 根据分段ID分割数据
    segments, zone_list = split_dataframe(marked_df, group_col='segment_id')
    
    # 3. 详细模式输出
    if verbose:
        print(f"数据集记录数: {len(df)}")
        print(f"检测到跳变点数量: {len(jump_events)}")
        print(f"分割成连续片段数: {len(segments)}")
        
        if not jump_events.empty:
            print(f"最大跳变间隔: {jump_events['gap_duration'].max():.1f}秒")
        
        for i, seg in enumerate(segments):
            duration = (seg[time_col].max() - seg[time_col].min()).total_seconds()
            print(f"\n片段 {i}: {zone_list[i][0]}→{zone_list[i][1]} ({len(seg)}条记录)")
            print(f"  时间范围: {seg[time_col].min()} → {seg[time_col].max()}")
            print(f"  持续时间: {duration:.1f}秒")
    
    return marked_df, jump_events, segments, zone_list
import matplotlib as mpl
import matplotlib.font_manager as fm
def visualize_timestamp_jumps(marked_df, time_col='timestamp', value_col='value', 
                              jump_col='is_jump', segment_col='segment_id',
                              figsize=(15, 8), title='时间序列跳变可视化'):
    """
    可视化时间序列中的跳变点和连续片段
    
    参数:
    :param marked_df: 标记后的DataFrame (来自detect_timestamp_jumps)
    :param time_col: 时间戳列名
    :param value_col: 值列名
    :param jump_col: 跳变点标记列名
    :param segment_col: 分段ID列名
    :param figsize: 图表尺寸
    :param title: 图表标题
    """
    # 确保时间列是datetime类型
    # === 添加字体设置代码 ===
    # 尝试使用系统支持中文的字体
    try:
        # Windows 系统常用字体
        mpl.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'KaiTi']
        # macOS/Linux 系统常用字体
        mpl.rcParams['font.sans-serif'] += ['WenQuanYi Micro Hei', 'Heiti SC', 'Songti SC']
        mpl.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
    except:
        # 尝试自动查找中文字体
        chinese_fonts = [f.name for f in fm.fontManager.ttflist if any('CJK' in f.name or 'Unicode' in f.name for f in f.name)]
        if chinese_fonts:
            mpl.rcParams['font.sans-serif'] = chinese_fonts[:3]  # 使用前三个找到的字体
    df = marked_df.copy()
    df[time_col] = pd.to_datetime(df[time_col])
    df['time_diff_sec'] = df[time_col].diff().dt.total_seconds()
    # 创建图表
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize, sharex=True, gridspec_kw={'height_ratios': [3, 1]})
    fig.suptitle(title, fontsize=16)
    
    # 获取唯一的分段ID
    segment_ids = df[segment_col].unique()
    
    # 为每个分段分配颜色
    colors = plt.cm.tab10(np.linspace(0, 1, len(segment_ids)))
    color_map = {seg_id: color for seg_id, color in zip(segment_ids, colors)}
    
    # 绘制时间序列
    for seg_id in segment_ids:
        segment = df[df[segment_col] == seg_id]
        ax1.plot(segment[time_col], segment[value_col], 
                 'o-', color=color_map[seg_id], 
                 label=f'片段 {int(seg_id)}')
    
    # 标记跳变点
    jump_points = df[df[jump_col]]
    if not jump_points.empty:
        ax1.scatter(jump_points[time_col], jump_points[value_col], 
                   color='red', s=100, zorder=5, 
                   label='时间跳变点')
    
    # 设置图表属性
    ax1.set_ylabel(value_col, fontsize=12)
    ax1.grid(True, linestyle='--', alpha=0.7)
    ax1.legend(loc='best')
    
    # 绘制时间间隔图
    # 绘制时间间隔
    ax2.plot(df[time_col], df['time_diff_sec'], 'o-', color='blue', label='时间间隔')
    
    # 标记异常间隔
    if not jump_points.empty:
        ax2.scatter(jump_points[time_col], jump_points['time_diff_sec'], 
                   color='red', s=100, zorder=5)
    
    # 添加阈值线
    if 'threshold_sec' in df.columns:
        threshold = df['threshold_sec'].iloc[0]
        ax2.axhline(y=threshold, color='orange', linestyle='--', label='阈值')
    else:
        # 尝试从数据中推断阈值
        if not jump_points.empty:
            min_jump = jump_points['time_diff_sec'].min()
            threshold = min_jump * 0.9
            ax2.axhline(y=threshold, color='orange', linestyle='--', label='推断阈值')
    
    # 设置图表属性
    ax2.set_xlabel('时间', fontsize=12)
    ax2.set_ylabel('时间间隔 (秒)', fontsize=12)
    ax2.grid(True, linestyle='--', alpha=0.7)
    ax2.legend(loc='best')
    
    # 格式化x轴为日期时间
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
    fig.autofmt_xdate()
    
    # 添加缺失部分高亮
    if not jump_points.empty:
        # 获取时间范围
        min_time = df[time_col].min()
        max_time = df[time_col].max()
        
        # 计算缺失时间段
        for i in range(len(jump_points)):
            jump_time = jump_points.iloc[i][time_col]
            
            # 修复：使用索引获取前一个时间点
            jump_idx = jump_points.index[i]
            if jump_idx > 0:  # 确保不是第一行
                prev_time = df.loc[jump_idx - 1, time_col]
            else:
                continue  # 跳过第一行
                
            # 计算缺失时间段
            gap_start = prev_time
            gap_end = jump_time
            
            # 修复矩形创建错误 - 使用正确的宽度计算
            gap_duration = (gap_end - gap_start).total_seconds()
            width_days = gap_duration / (24 * 3600)  # 转换为天数
            
            # 在时间序列图上添加矩形
            rect = Rectangle(
                (mdates.date2num(gap_start), ax1.get_ylim()[0]), 
                width_days, 
                ax1.get_ylim()[1] - ax1.get_ylim()[0],
                alpha=0.2, color='red'
            )
            ax1.add_patch(rect)
            
            # 在时间间隔图上添加文本
            ax2.text(
                mdates.date2num(gap_start + (gap_end - gap_start)/2), 
                gap_duration * 1.1, 
                f'缺失: {gap_duration:.1f}秒',
                ha='center', va='bottom', fontsize=9,
                bbox=dict(facecolor='white', alpha=0.8)
            )
    
    plt.tight_layout()
    plt.subplots_adjust(top=0.9)
    return fig
 
############################################################
# 模块 2 结束
############################################################

############################################################
# 模块 4 
# 处理从数据库中拉取的文件
# 最终依靠：process_and_merge_raw_df
# 层级结构：
# 1. 第一层套壳 merge_file ：文件层（直接处理CSV文件）
# 2. 第二层套壳 generate_merged_data ：生成合并文件
# 3. 第三层套壳 generate_merged_data_from_folder ：处理文件夹内的文件
############################################################

def merge_file(add_full_file_name, 
               history_full_file_name, 
               rule='1min', 
               min_valid_columns=60, 
               verbose=False,
               df_1_process_fun=None,
               df_2_process_fun=None,
               merged_process_fun=None):
    '''
    给 process_and_merge_raw_df 套了一个文件名壳子
    输入两个文件路径，读取CSV文件后调用核心处理函数进行合成操作
    
    参数:
        add_full_file_name: ADD数据文件的完整路径
        history_full_file_name: HISTORY数据文件的完整路径
        rule: 处理规则（默认'1min'）
        min_valid_columns: 最小有效列数（默认60）
        verbose: 是否显示详细输出（默认False）
    
    返回:
        marked_df, jump_events, segments, zone_list 核心处理函数的返回结果
    '''
    # 验证文件是否存在并输出状态
    if verbose:
        print(add_full_file_name, f'{"存在" if os.path.exists(add_full_file_name) else "不存在"}')
        print(history_full_file_name, f'{"存在" if os.path.exists(history_full_file_name) else "不存在"}')
    
    if verbose:
        print('读取CSV文件...')
    
    # 读取ADD和HISTORY数据
    add_df = pd.read_csv(add_full_file_name)
    history_df = pd.read_csv(history_full_file_name)
    
    if verbose:
        print('合并数据中...')
    #####################################################
    # 核心代码
    #####################################################
    # 调用核心处理函数
    marked_df, jump_events, segments, zone_list = process_and_merge_raw_df(
        add_df, history_df, rule=rule, min_valid_columns=min_valid_columns,
        df_1_process_fun=df_1_process_fun,
        df_2_process_fun=df_2_process_fun,
        merged_process_fun=merged_process_fun
    )
    
    return marked_df, jump_events, segments, zone_list


def generate_merged_data(add_full_file_name, 
                         history_full_file_name, 
                         merged_full_file_name, 
                         rule='1min', 
                         min_valid_columns=60, 
                         verbose=False, 
                         rebuild=True,
                         df_1_process_fun=None,
                         df_2_process_fun=None,
                         merged_process_fun=None):
    '''
    生成合并数据文件
    
    参数:
        add_full_file_name: ADD数据文件的完整路径
        history_full_file_name: HISTORY数据文件的完整路径
        merged_full_file_name: 合并后数据保存的完整路径
        rule: 处理规则（默认'1min'）
        min_valid_columns: 最小有效列数（默认60）
        verbose: 是否显示详细输出（默认False）
        rebuild: 如果目标文件已存在是否重新生成（默认True）
    
    返回:
        如果跳过生成则返回False，否则生成文件后无返回
    '''
    if verbose:
        # 检查合并文件是否存在
        print(merged_full_file_name, f'{"存在" if os.path.exists(merged_full_file_name) else "不存在"}')
    
    # 如果文件存在且不需要重建，则跳过
    if os.path.exists(merged_full_file_name) and not rebuild:
        if verbose:
            print('文件已存在，跳过生成')
        return False
    else:
        if verbose:
            print('开始生成...')
        #####################################################
        # 核心代码
        #####################################################
        # 调用merge_file函数处理数据
        marked_df, jump_events, segments, zone_list = merge_file(
            add_full_file_name, 
            history_full_file_name, 
            rule=rule, 
            min_valid_columns=min_valid_columns, 
            verbose=verbose,
            df_1_process_fun=df_1_process_fun,
            df_2_process_fun=df_2_process_fun,
            merged_process_fun=merged_process_fun
        )
        
        # 保存处理后的数据
        marked_df.to_csv(merged_full_file_name, index=False)
        
        return True


import os
def generate_merged_data_from_folder(give_folder, 
                                     verbose=False, 
                                     rule='1min', 
                                     min_valid_columns=60, 
                                     rebuild=False,
                                     df_1_process_fun=None,
                                     df_2_process_fun=None,
                                     merged_process_fun=None):
    '''
    处理给定文件夹下的所有月份数据，并增加记录功能
    
    参数:
        give_folder: 包含月份子文件夹的根目录
        verbose: 是否显示详细输出（默认False）
        rule: 处理规则（默认'1min'）
        min_valid_columns: 最小有效列数（默认60）
        rebuild: 是否重建已存在的合并文件（默认False）
    '''
    # 初始化记录列表
    records = []
    
    # 获取所有月份子文件夹
    folder_list = glob(os.path.join(give_folder, '*/'))
    
    if verbose:
        print(f'找到以下月份文件夹: {folder_list}')
    
    # 遍历每个月份文件夹
    for folder in folder_list:
        # 获取文件夹名称（不带路径）
        folder_name = Path(folder).stem
        
        # 构建文件路径
        add_full_file_name = os.path.join(folder, f'add_{folder_name}.csv')
        history_full_file_name = os.path.join(folder, f'history_{folder_name}.csv')
        
        # 构建合并文件名（包含规则和最小有效列数）
        merged_file_name = f'merged_{folder_name}_{rule}_{min_valid_columns}.csv'
        merged_full_file_name = os.path.join(folder, merged_file_name)
        
        # 记录开始状态
        record = {
            "根文件夹": give_folder,
            "子文件夹": folder_name,
            "add_file_name": f'add_{folder_name}.csv',
            "history_file_name": f'history_{folder_name}.csv',
            "merged_file_name": merged_file_name,
            "rule": rule,
            "min_valid_columns": min_valid_columns,
            "处理状态": "开始处理"
        }
        records.append(record)
        
        # 检查输入文件是否存在
        add_exists = os.path.exists(add_full_file_name)
        history_exists = os.path.exists(history_full_file_name)
        
        # 记录文件存在状态
        record["处理状态"] = f"输入文件检查: ADD {add_exists}, HISTORY {history_exists}"
        
        # 仅当两个输入文件都存在时才处理
        if add_exists and history_exists:
            # 记录处理前状态
            if os.path.exists(merged_full_file_name):
                record["处理状态"] = "已存在合并文件，准备检查是否需要重建"
            else:
                record["处理状态"] = "无合并文件，准备生成"
            #####################################################
            # 核心代码
            #####################################################

            # 生成合并数据 - 原代码保持不变
            generate_merged_data(
                add_full_file_name, 
                history_full_file_name, 
                merged_full_file_name, 
                rule=rule, 
                min_valid_columns=min_valid_columns, 
                rebuild=rebuild, 
                verbose=verbose,
                df_1_process_fun=df_1_process_fun,
                df_2_process_fun=df_2_process_fun,
                merged_process_fun=merged_process_fun
            )
            
            # 记录处理后状态
            if os.path.exists(merged_full_file_name):
                if rebuild:
                    record["处理状态"] = "成功生成或重建合并文件"
                else:
                    record["处理状态"] = "已存在合并文件，未重建"
            else:
                record["处理状态"] = "处理后未生成合并文件"
        else:
            missing_files = []
            if not add_exists:
                missing_files.append("ADD文件")
            if not history_exists:
                missing_files.append("HISTORY文件")
            record["处理状态"] = f"跳过处理: 缺失{', '.join(missing_files)}"
    
    # 在所有处理完成后，保存记录
    record_df = pd.DataFrame(records)
    record_file = os.path.join(give_folder, "processing_records.csv")
    record_df.to_csv(record_file, index=False)
    
    if verbose:
        print(f"处理记录已保存至: {record_file}")

def read_merged_df_from_dataset_df(dataset_df,index):
    '''
    读取merge_df
    '''
    a_merged_df_full_file_path=os.path.join(dataset_df['根文件夹'][index],dataset_df['子文件夹'][index].astype(str),dataset_df['merged_file_name'][index])
    a_merged_df=pd.read_csv(a_merged_df_full_file_path)
    return a_merged_df
def read_merged_df_from_dataset_csv(dataset_csv_full_file_path,index):
    '''
    读取merge_df
    '''
    dataset_df=pd.read(dataset_csv_full_file_path)
    return read_merged_df_from_dataset_df(dataset_df,index)

############################################################
# 模块 4 结束
############################################################



############################################################
# 模块 3 
# 合并连个数据表：两个数据表中都存在数据缺失，且缺失点不同，timestamp也不对齐
# 下面方法有很大问题，没有应用
############################################################


def filter_long_segments(segments, min_duration_min=180,verbose=False):
    """
    筛选持续时间超过指定阈值的片段
    
    :param segments: 分割后的DataFrame片段列表
    :param min_duration_min: 最小持续时间（分钟），默认为180分钟
    :return: 满足条件的片段列表
    """
    long_segments = []
    
    for segment in segments:
        # 计算片段持续时间
        start_time = segment['timestamp'].min()
        end_time = segment['timestamp'].max()
        duration_min = (end_time - start_time).total_seconds() / 60
        
        # 检查是否满足最小持续时间要求
        if duration_min >= min_duration_min:
            # 添加持续时间信息（便于后续分析）
            segment['segment_duration_min'] = duration_min
            segment['segment_start'] = start_time
            segment['segment_end'] = end_time
            
            long_segments.append(segment)
    if verbose:
        print(f'原来有{len(segments)}个数据片段，大于{min_duration_min}分钟的数据片段有{len(long_segments)}个')
    return long_segments

# 示例使用
# 假设你已经有了分割后的segments（来自之前的detect_and_split_jumps函数）
# long_segments = filter_long_segments(segments, min_duration_min=180)

# print(f"总片段数: {len(segments)}")
# print(f"满足条件的片段数: {len(long_segments)}")

# # 输出满足条件的片段详情
# for i, seg in enumerate(long_segments):
#     print(f"\n片段 #{i+1}:")

#     print(f"  持续时间: {seg['segment_duration_min'][0]:.1f} 分钟")
#     print(f"  数据点数: {len(seg)}")
#     print(f"  平均采样间隔: {seg['timestamp'].diff().dt.total_seconds().mean():.1f} 秒")
from datetime import timedelta

def truncate_to_full_minutes(df, sampling_interval=5):
    """
    去除片段首尾不满整分钟的数据
    
    :param df: 输入的数据片段
    :param sampling_interval: 采样间隔（秒）
    :return: 处理后的数据片段
    """
    if df.empty:
        return df
    
    # 1. 按时间排序
    df = df.sort_values('timestamp').reset_index(drop=True)
    
    # 2. 计算每个分钟桶的数据点
    df['minute_bucket'] = df['timestamp'].dt.floor('min')
    counts_per_minute = df['minute_bucket'].value_counts().sort_index()
    
    # 3. 确定第一个完整分钟
    points_per_minute = 60 // sampling_interval
    first_valid_minute = None
    last_valid_minute = None
    
    # 查找第一个完整分钟
    for minute in counts_per_minute.index:
        count = counts_per_minute[minute]
        if count >= points_per_minute:  # 至少有完整的一分钟数据
            first_valid_minute = minute
            break
    
    # 查找最后一个完整分钟（从后往前）
    # 修复：使用索引的反转而不是items()的反转
    for minute in counts_per_minute.index[::-1]:
        count = counts_per_minute[minute]
        if count >= points_per_minute:
            last_valid_minute = minute
            break
    
    # 4. 截取有效部分
    if first_valid_minute is not None and last_valid_minute is not None:
        start_time = first_valid_minute
        end_time = last_valid_minute + timedelta(minutes=1)  # 包含到这一分钟结束
        
        truncated_df = df[(df['timestamp'] >= start_time) & 
                          (df['timestamp'] < end_time)].copy()
        return truncated_df
    
    # 如果没有完整分钟数据，返回空
    return pd.DataFrame(columns=df.columns)

def merge_segments(add_segments, tishengji_segments, sampling_interval=5, min_overlap_min=5, verbose=False):
    """
    简单匹配并合并Add和Tishengji片段
    
    :param add_segments: Add片段列表（已去除不满分钟）
    :param tishengji_segments: Tishengji片段列表（已去除不满分钟）
    :param sampling_interval: 采样间隔（秒）
    :param min_overlap_min: 最小重叠时间（分钟），默认为5分钟
    :param verbose: 是否打印详细合并信息
    :return: 合并后的片段列表
    """
    merged_segments = []
    matched_tis_indices = set()  # 记录已匹配的Tishengji片段索引
    merge_stats = {
        'total_add_segments': len(add_segments),
        'total_tis_segments': len(tishengji_segments),
        'matched_add': 0,
        'matched_tis': 0,
        'skipped_empty_overlap': 0,
        'low_match_quality': 0,
        'empty_merge': 0
    }
    
    if verbose:
        print(f"开始合并片段：")
        print(f" - 包含 {len(add_segments)} 个Add片段")
        print(f" - 包含 {len(tishengji_segments)} 个Tishengji片段")
        print(f" - 最小重叠时间要求: {min_overlap_min}分钟")
        print(f" - 采样间隔: {sampling_interval}秒")
    
    # 遍历所有Add片段
    for add_idx, add_seg in enumerate(add_segments):
        if add_seg.empty:
            if verbose:
                print(f"跳过 Add片段#{add_idx}: 空片段")
            continue
            
        # 获取Add片段的时间范围
        add_start = add_seg['timestamp'].min()
        add_end = add_seg['timestamp'].max()
        add_duration = (add_end - add_start).total_seconds() / 60
        add_count = len(add_seg)
        
        if verbose:
            print(f"\n处理 Add片段#{add_idx}:")
            print(f"  时间范围: {add_start} 到 {add_end}")
            print(f"  点数: {add_count}, 时长: {add_duration:.2f}分钟")
        
        best_match = None
        best_quality = 0
        
        # 遍历所有Tishengji片段
        for tis_idx, tis_seg in enumerate(tishengji_segments):
            skip_reason = None
            
            if tis_seg.empty:
                skip_reason = "Tishengji片段为空"
            elif tis_idx in matched_tis_indices:
                skip_reason = "该Tishengji片段已被其他Add片段匹配"
                
            if skip_reason and verbose:
                print(f"  × 跳过 Tis片段#{tis_idx}: {skip_reason}")
                continue
            
            tis_start = tis_seg['timestamp'].min()
            tis_end = tis_seg['timestamp'].max()
            tis_duration = (tis_end - tis_start).total_seconds() / 60
            tis_count = len(tis_seg)
            
            # 计算重叠时间
            overlap_start = max(add_start, tis_start)
            overlap_end = min(add_end, tis_end)
            
            if overlap_start < overlap_end:
                overlap_duration = (overlap_end - overlap_start).total_seconds() / 60
                
                if verbose:
                    print(f"  检查 Tis片段#{tis_idx}:")
                    print(f"    - Tis时间范围: {tis_start} 到 {tis_end}")
                    print(f"    - Tis点数: {tis_count}, 时长: {tis_duration:.2f}分钟")
                    print(f"    - 重叠时长: {overlap_duration:.2f}分钟")
                
                if overlap_duration >= min_overlap_min:
                    # 计算匹配质量
                    match_quality = min(overlap_duration / add_duration, overlap_duration / tis_duration)
                    
                    if verbose:
                        match_perf = "好" if match_quality > 0.8 else "中等" if match_quality > 0.5 else "一般"
                        print(f"    √ 满足最小重叠要求 ({min_overlap_min}分钟)")
                        print(f"    - 匹配质量: {match_quality:.2f} ({match_perf})")
                    
                    # 尝试合并片段
                    add_overlap = add_seg[
                        (add_seg['timestamp'] >= overlap_start) & 
                        (add_seg['timestamp'] <= overlap_end)
                    ].copy()
                    
                    tis_overlap = tis_seg[
                        (tis_seg['timestamp'] >= overlap_start) & 
                        (tis_seg['timestamp'] <= overlap_end)
                    ].copy()
                    
                    # 检查提取的数据是否为空
                    if add_overlap.empty or tis_overlap.empty:
                        if verbose:
                            print(f"    × 警告: 提取的Add或Tis数据为空 (Add:{len(add_overlap)}点, Tis:{len(tis_overlap)}点)")
                        merge_stats['skipped_empty_overlap'] += 1
                        continue
                    
                    # 对齐时间戳精度
                    add_overlap['timestamp'] = add_overlap['timestamp'].dt.floor('min')
                    tis_overlap['timestamp'] = tis_overlap['timestamp'].dt.floor('min')
                    
                    # 合并数据
                    merged_seg = pd.merge(
                        add_overlap,
                        tis_overlap,
                        on='timestamp',
                        how='inner',
                        suffixes=('_add', '_tis')
                    )
                    
                    if merged_seg.empty:
                        if verbose:
                            add_timestamps = add_overlap['timestamp'].head(5).dt.strftime('%Y-%m-%d %H:%M:%S').tolist()
                            tis_timestamps = tis_overlap['timestamp'].head(5).dt.strftime('%Y-%m-%d %H:%M:%S').tolist()
                            print(f"    × 警告: 合并后数据为空!")
                            print(f"    - Add时间戳示例: {add_timestamps}")
                            print(f"    - Tis时间戳示例: {tis_timestamps}")
                        merge_stats['empty_merge'] += 1
                        continue
                    merged_segments.append(merged_seg)
                    if verbose:
                        print(f"    √ 成功创建合并片段，包含{len(merged_seg)}个点")
                    
                    # 添加元数据
                    merged_seg['overlap_duration_min'] = overlap_duration
                    merged_seg['add_segment_id'] = add_idx
                    merged_seg['tis_segment_id'] = tis_idx
                    merged_seg['match_quality'] = match_quality
                    
                    # 更新最佳匹配
                    # if match_quality > best_quality:
                    #     best_match = merged_seg
                    #     best_quality = match_quality
                
                elif verbose:
                    print(f"    × 跳过: 重叠时长不足 ({overlap_duration:.2f}分钟 < {min_overlap_min}分钟)")
            
            elif verbose:
                print(f"    × 跳过 Tis片段#{tis_idx}: 无有效重叠")
            if verbose:
                print()
        # 选择最佳匹配片段（如果有）
        # if best_match is not None:
        #     if best_quality < 0.3 and verbose:
        #         print(f"  警告: 添加片段#{add_idx}匹配质量较低 ({best_quality:.2f})")
        #         merge_stats['low_match_quality'] += 1
            
        #     merged_segments.append(best_match)
        #     matched_tis_indices.add(best_match['tis_segment_id'].iloc[0])
        #     merge_stats['matched_add'] += 1
        #     merge_stats['matched_tis'] += 1
    
    # 最终报告
    if verbose:
        print(f"\n合并结果统计:")
        print(f" - 成功匹配: {merge_stats['matched_add']}个Add片段和{merge_stats['matched_tis']}个Tis片段")
        print(f" - 跳过重叠区段数据为空: {merge_stats['skipped_empty_overlap']}次")
        print(f" - 合并后数据为空: {merge_stats['empty_merge']}次")
        print(f" - 低匹配质量: {merge_stats['low_match_quality']}次")
        
        unmatched_tis = len(tishengji_segments) - merge_stats['matched_tis']
        unmatched_add = len(add_segments) - merge_stats['matched_add']
        
        if unmatched_tis:
            print(f"警告: {unmatched_tis}个Tishengji片段未匹配")
        if unmatched_add:
            print(f"警告: {unmatched_add}个Add片段未匹配")
        
        print(f"\n总计生成 {len(merged_segments)} 个有效合并片段")
    
    return merged_segments

def process_all_segments(segments, sampling_interval=5,verbose=False):
    """
    处理所有片段：去除首尾不满整分钟的数据
    
    :param segments: 原始片段列表
    :param sampling_interval: 采样间隔（秒）
    :return: 处理后的片段列表
    """
    processed_segments = []
    
    for seg in segments:
        # 应用去除不满整分钟数据的函数
        truncated = truncate_to_full_minutes(seg, sampling_interval)
        
        if not truncated.empty:
            # 添加处理信息
            truncated['original_length'] = len(seg)
            truncated['truncated_length'] = len(truncated)
            truncated['percent_retained'] = len(truncated) / len(seg)
            processed_segments.append(truncated)
    if verbose:
        print(f"处理结果: {len(segments)} -> {len(processed_segments)}个有效片段")
    return processed_segments


import os

def process_and_merge_segments(add_segments_raw, tishengji_segments_raw, sampling_interval=5, verbose=True):
    """
    处理原始数据并合并片段（核心功能）
    
    :param add_segments_raw: 原始Add片段列表
    :param tishengji_segments_raw: 原始Tishengji片段列表
    :param sampling_interval: 采样间隔（秒）
    :param verbose: 是否打印处理详情
    :return: 合并后的片段列表
    """
    if verbose:
        print("="*50)
        print("处理Add片段...")
    add_segments_processed = process_all_segments(add_segments_raw, sampling_interval,verbose=verbose)
    
    if verbose:
        print("\n" + "="*50)
        print("处理Tishengji片段...")
    tis_segments_processed = process_all_segments(tishengji_segments_raw, sampling_interval,verbose=verbose)
    
    if verbose:
        print("\n" + "="*50)
        print("合并片段...")
    merged_segments = merge_segments(add_segments_processed, tis_segments_processed, sampling_interval,verbose=verbose)
    
    if verbose:
        print(f'合并片段数量: {len(merged_segments)}')
        if not merged_segments:
            print("警告: 没有合并片段产生")
    
    return merged_segments


def save_segments(segments, output_dir="segments", 
                 with_analysis=False, sampling_interval=5,
                 group_by_quality=False, save_analysis_report=True,
                 verbose=True):
    """
    保存片段（可选择分析后保存）
    
    :param segments: 要保存的片段列表（DataFrame列表）
    :param output_dir: 保存目录
    :param with_analysis: 是否进行分析后保存
    :param sampling_interval: 采样间隔（用于分析）
    :param group_by_quality: 是否按质量分类保存（仅当with_analysis=True时有效）
    :param save_analysis_report: 是否保存分析报告
    :param verbose: 是否打印保存详情
    :return: 分析报告DataFrame（如果进行了分析），否则None
    """
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    if not segments:
        if verbose:
            print("警告: 没有可保存的片段")
        return None
    
    analysis_df = None
    
    # 如果要求分析后保存
    if with_analysis and verbose:
        print("\n执行质量分析用于保存...")
    
    if with_analysis:
        segment_info = []
        
        for i, seg in enumerate(segments):
            if seg.empty:
                continue
                
            # 计算基本指标
            start_time = seg['timestamp'].min()
            end_time = seg['timestamp'].max()
            duration_min = (end_time - start_time).total_seconds() / 60
            num_points = len(seg)
            
            # 计算数据完整度
            expected_points = duration_min * 60 / sampling_interval
            coverage = num_points / expected_points if expected_points > 0 else 0
            
            # 质量分类
            quality_class = classify_segment_quality(seg, sampling_interval, coverage)
            
            segment_info.append({
                'segment_id': i,
                'start_time': start_time,
                'end_time': end_time,
                'duration_min': duration_min,
                'num_points': num_points,
                'coverage': coverage,
                'quality_class': quality_class
            })
            
        analysis_df = pd.DataFrame(segment_info)
        
        # 保存分析报告
        if save_analysis_report:
            report_path = os.path.join(output_dir, "segment_analysis_report.csv")
            analysis_df.to_csv(report_path, index=False)
            if verbose:
                print(f"已保存分析报告: {report_path}")
    
    if verbose:
        print("\n" + "="*50)
        print("保存片段...")
    
    saved_count = 0
    
    # 按质量分组保存
    if with_analysis and group_by_quality:
        # 创建各质量目录
        if analysis_df is not None:
            for quality_class in set(analysis_df['quality_class']):
                os.makedirs(os.path.join(output_dir, f"quality_{quality_class}"), exist_ok=True)
        
        if verbose:
            print("按质量分类保存:")
        for i, seg in enumerate(segments):
            if seg.empty or (with_analysis and i >= len(analysis_df)):
                continue
                
            # 确定质量分类
            quality = analysis_df.loc[i, 'quality_class'] if analysis_df is not None else "未知"
            
            # 确定文件名
            start_str = seg['timestamp'].min().strftime('%Y%m%d_%H%M')
            end_str = seg['timestamp'].max().strftime('%Y%m%d_%H%M')
            quality_dir = os.path.join(output_dir, f"quality_{quality}")
            os.makedirs(quality_dir, exist_ok=True)
            filename = os.path.join(quality_dir, f"segment_{i}_{start_str}_to_{end_str}.csv")
            
            # 保存
            seg.to_csv(filename, index=False)
            saved_count += 1
            if verbose:
                print(f"已保存[{quality}]片段 {i}: {filename}")
    
    # 直接保存
    else:
        if verbose:
            print("直接保存:")
        all_dir = os.path.join(output_dir, "all_segments")
        os.makedirs(all_dir, exist_ok=True)
        
        for i, seg in enumerate(segments):
            if seg.empty:
                continue
                
            # 确定文件名
            start_str = seg['timestamp'].min().strftime('%Y%m%d_%H%M')
            end_str = seg['timestamp'].max().strftime('%Y%m%d_%H%M')
            filename = os.path.join(all_dir, f"segment_{i}_{start_str}_to_{end_str}.csv")
            
            # 保存
            seg.to_csv(filename, index=False)
            saved_count += 1
            if verbose:
                print(f"已保存片段 {i}: {filename}")
    
    if verbose:
        print(f"\n已保存 {saved_count} 个片段到目录: {output_dir}")
    
    return analysis_df


def process_merge_and_save(add_df, tishengji_df, sampling_interval=5,
                          output_dir="processed_data", save_csv=False,save_directly=False, 
                          verbose=True, **save_kwargs):
    """
    集成处理、合并和保存功能
    
    :param add_segments_raw: 原始Add片段列表
    :param tishengji_segments_raw: 原始Tishengji片段列表
    :param sampling_interval: 采样间隔（秒）
    :param output_dir: 输出目录
    :param save_directly: 是否直接保存（不分析）
    :param verbose: 是否打印处理详情
    :param save_kwargs: 传递给save_segments的参数
    :return: (合并后的片段列表, 分析报告DataFrame（如有）)
    """
    # 处理并合并数据
    add_segments=detect_and_split_jumps(add_df,jump_threshold=120,verbose=verbose)
    tishengji_segments=detect_and_split_jumps(tishengji_df,jump_threshold=10,verbose=verbose)
    # if verbose:
        # print(len(tisehngji_long_segments))
    add_long_segments=filter_long_segments(add_segments,180)
    tisehngji_long_segments=filter_long_segments(tishengji_segments,180)

    merged_segments = process_and_merge_segments(
        add_long_segments,
        tisehngji_long_segments,
        sampling_interval,
        verbose=verbose
    )
    
    if not merged_segments:
        if verbose:
            print("没有合并片段产生，跳过保存")
        return [], None
    if save_csv:
        # 分析保存参数
        if save_directly:
            save_kwargs['with_analysis'] = False
        
        # 保存数据
        analysis_df = save_segments(
            merged_segments, 
            output_dir=output_dir,
            sampling_interval=sampling_interval,
            verbose=verbose,
            **save_kwargs
        )
        
        return merged_segments, analysis_df
    else:
        return merged_segments,None

def classify_segment_quality(segment, sampling_interval, coverage, avg_interval, std_interval):
    """
    为片段分配质量等级
    
    :param segment: 数据片段
    :param sampling_interval: 采样间隔（秒）
    :param coverage: 数据完整度
    :param avg_interval: 平均时间间隔
    :param std_interval: 时间间隔标准差
    :return: 质量等级标签
    """
    # 检查时间间隔稳定性
    interval_deviation = abs(avg_interval - sampling_interval)
    
    # 分配质量等级
    if (coverage > 0.98 and 
        interval_deviation < 0.1 and 
        std_interval < 0.1):
        return "A级（完美）"
    elif (coverage > 0.95 and 
          interval_deviation < 0.5 and 
          std_interval < 0.5):
        return "B级（良好）"
    elif coverage > 0.9:
        return "C级（可用）"
    else:
        return "D级（问题）"


def visualize_quality_distribution(analysis_df,sampling_interval=5):
    """
    可视化质量分布
    """
    import matplotlib as mpl
    mpl.rcParams["font.family"] = "FangSong"  # 设置全局字体为仿宋
    mpl.rcParams["axes.unicode_minus"] = False 
    if analysis_df.empty:
        return
        
    plt.figure(figsize=(12, 8))
    
    # 质量分类饼图
    plt.subplot(2, 2, 1)
    quality_counts = analysis_df['quality_class'].value_counts()
    plt.pie(quality_counts, labels=quality_counts.index, autopct='%1.1f%%')
    plt.title('质量分类分布')
    
    # 持续时间箱线图
    plt.subplot(2, 2, 2)
    analysis_df.boxplot(column='duration_min', by='quality_class', grid=False)
    plt.title('持续时间分布')
    plt.suptitle('')
    plt.xlabel('质量等级')
    plt.ylabel('持续时间（分钟）')
    
    # 完整度散点图
    plt.subplot(2, 2, 3)
    for quality in analysis_df['quality_class'].unique():
        subset = analysis_df[analysis_df['quality_class'] == quality]
        plt.scatter(subset['duration_min'], subset['coverage'], label=quality, alpha=0.7)
    plt.title('持续时间 vs 数据完整度')
    plt.xlabel('持续时间（分钟）')
    plt.ylabel('数据完整度')
    plt.legend()
    
    # 时间间隔稳定性
    plt.subplot(2, 2, 4)
    for quality in analysis_df['quality_class'].unique():
        subset = analysis_df[analysis_df['quality_class'] == quality]
        plt.scatter(subset['avg_interval'], subset['std_interval'], label=quality, alpha=0.7)
    plt.axvline(x=sampling_interval, color='r', linestyle='--', label='期望间隔')
    plt.title('时间间隔稳定性')
    plt.xlabel('平均间隔（秒）')
    plt.ylabel('间隔标准差（秒）')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig('quality_distribution.png')
    plt.show()
    print("保存质量分布图: quality_distribution.png")


def visualize_segment(segment, sampling_interval):
    """
    可视化单个片段
    """
    if segment.empty:
        return
        
    plt.figure(figsize=(14, 10))
    
    # 1. 时间序列图
    plt.subplot(3, 1, 1)
    
    # 找出数值列
    numeric_cols = segment.select_dtypes(include=[np.number]).columns
    
    # 找出Add相关的列
    add_cols = [col for col in segment.columns if '_add' in col and col in numeric_cols]
    tis_cols = [col for col in segment.columns if '_tis' in col and col in numeric_cols]
    
    if add_cols and tis_cols:
        # 使用第一个找到的数值列
        add_col = add_cols[0]
        tis_col = tis_cols[0]
        
        plt.plot(segment['timestamp'], segment[add_col], 'b-', label='Add数据')
        plt.plot(segment['timestamp'], segment[tis_col], 'g-', label='Tishengji数据')
        plt.title('数据时间序列')
        plt.legend()
    
    # 2. 时间间隔图
    plt.subplot(3, 1, 2)
    segment['time_diff'] = segment['timestamp'].diff().dt.total_seconds()
    plt.plot(segment['timestamp'][1:], segment['time_diff'][1:], 'r.')
    plt.axhline(y=sampling_interval, color='gray', linestyle='--', label='期望间隔')
    plt.title('时间间隔序列')
    plt.ylim(max(0, sampling_interval-2), sampling_interval+2)
    plt.ylabel('间隔（秒）')
    plt.legend()
    
    # 3. 数据点分布
    plt.subplot(3, 1, 3)
    segment['minute'] = segment['timestamp'].dt.floor('min')
    counts_per_minute = segment['minute'].value_counts().sort_index()
    plt.bar(counts_per_minute.index, counts_per_minute.values, width=0.01)
    plt.axhline(y=60/sampling_interval, color='r', linestyle='--', label='期望点数')
    plt.title('每分钟数据点数')
    plt.ylabel('点数')
    plt.xticks(rotation=45)
    plt.legend()
    
    plt.tight_layout()
    plt.show()


# 使用示例
# if __name__ == "__main__":
#     import numpy as np
#     from matplotlib import pyplot as plt
#     import matplotlib as mpl
#     mpl.rcParams["font.family"] = "FangSong"  # 设置全局字体为仿宋
#     mpl.rcParams["axes.unicode_minus"] = False  # 确保负号显示正常
#     import os
    
#     # 假设已有add_segments_raw和tishengji_segments_raw
#     sampling_interval = 5
    
#     # 运行完整工作流
#     merged_segments, analysis_df = full_workflow_with_quality_classification(
#         add_long_segments,
#         tisehngji_long_segments,
#         sampling_interval
#     )
    
#     # 可视化第一个片段
#     if merged_segments:
#         visualize_segment(merged_segments[0], sampling_interval)
############################################################
# 模块 3 结束
############################################################