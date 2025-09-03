import pandas as pd
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt
from typing import Literal,List,Tuple

##################################################################################
# filter 
##################################################################################
def moving_average_filter(series, window_size=20, center=True):
    """
    移动平均滤波器（简单低频滤波）
    
    参数:
    series (pd.Series): 待滤波的数据序列
    window_size (int): 滑动窗口大小(越大滤波效果越强)
    center (bool): 是否居中计算平均值
    
    返回:
    pd.Series: 滤波后的数据
    """
    return series.rolling(window=window_size, min_periods=1, center=center).mean()

def exponential_smoothing(series, span=30):
    """
    指数平滑滤波器（对近期数据赋予更大权重）
    
    参数:
    series (pd.Series): 待滤波的数据序列
    span (int): 平滑系数(越大滤波效果越强)
    
    返回:
    pd.Series: 滤波后的数据

    """
    return series.ewm(span=span, adjust=False).mean()

def butterworth_lowpass(series, cutoff_freq, sampling_freq=None, order=4):
    """
    Butterworth低通滤波器（专业级低频滤波）
    
    参数:
    series (pd.Series): 待滤波的数据序列
    cutoff_freq (float): 截止频率(Hz) - 保留低于此频率的信号
    sampling_freq (float): 可选，采样频率(Hz)。若未提供则自动计算
    order (int): 滤波器阶数(2-6)
    
    返回:
    pd.Series: 滤波后的数据
    QB:sfreq=0.5
    cutoff_freq=0.02=>振幅
    """
    # 自动计算采样频率（如果未提供）
    if sampling_freq is None:
        timestamps = series.index
        if isinstance(timestamps, pd.DatetimeIndex):
            time_diffs = np.diff(timestamps).mean() / pd.Timedelta(seconds=1)
            sampling_freq = 1 / time_diffs
        else:
            raise ValueError("索引不是时间类型，请提供sampling_freq参数")
    
    # 设计Butterworth滤波器
    nyquist_freq = 0.5 * sampling_freq
    normal_cutoff = cutoff_freq / nyquist_freq
    b, a = signal.butter(N=order, Wn=normal_cutoff, btype='lowpass')
    
    # 应用前向-后向滤波(避免相位偏移)
    return pd.Series(
        signal.filtfilt(b, a, series.values),
        index=series.index,
        name=f'{series.name}_filtered'
    )

def fft_lowpass(series, cutoff_freq, sampling_freq=None):
    """
    基于FFT的低频滤波器（频域滤波）
    
    参数:
    series (pd.Series): 待滤波的数据序列
    cutoff_freq (float): 截止频率(Hz)
    sampling_freq (float): 可选，采样频率(Hz)
    
    返回:
    pd.Series: 滤波后的数据
    
    QB:sfreq=0.5
    cutoff_freq=0.02=>振幅
    """

    # 自动计算采样频率
    if sampling_freq is None:
        timestamps = series.index
        if isinstance(timestamps, pd.DatetimeIndex):
            time_diffs = np.diff(timestamps).mean() / pd.Timedelta(seconds=1)
            sampling_freq = 1 / time_diffs
        else:
            # 对于非时间序列，使用索引差值
            time_diffs = np.diff(series.index).mean()
            sampling_freq = 1 / time_diffs
    
    # FFT变换
    fft_result = np.fft.rfft(series.values)
    freqs = np.fft.rfftfreq(len(series), 1 / sampling_freq)
    
    # 创建滤波掩模
    mask = np.abs(freqs) <= cutoff_freq
    
    # 应用滤波
    filtered_fft = fft_result.copy()
    filtered_fft[~mask] = 0
    
    # 逆变换重构信号
    return pd.Series(
        np.fft.irfft(filtered_fft, n=len(series)),
        index=series.index,
        name=f'{series.name}_filtered'
    )
##################################################################################
# standard value map
# 将随机数值映射到振幅控制挡位
##################################################################################

import numpy as np
import pandas as pd

def map_to_half(value):
    """
    将数值映射到整数 + 0.5
    规则:
    1. 对于整数：值变为该整数 + 0.5
    2. 对于小数部分不为0.5的非整数：值变为该数向下取整 + 0.5
    
    参数:
    value (int/float): 数值
    
    返回:
    float: 映射后的值
    """
    if value.is_integer():
        return value + 0.5
    return np.floor(value) + 0.5

# 向量化版本用于处理Pandas Series
def vectorized_map_to_half(series):
    """
    Pandas Series版本的映射函数
    
    参数:
    series (pd.Series): 待处理的数据序列
    
    返回:
    pd.Series: 处理后的数据序列
    """
    # 整数判断: 小数部分为0的为整数
    is_integer = (series % 1 == 0)
    
    # 整数处理: 值 + 0.5
    # 非整数处理: 向下取整 + 0.5
    return np.where(is_integer, series + 0.5, np.floor(series) + 0.5)



##################################################################################
#  zones
#  检出 区段信息
##################################################################################

def find_constant_zones(series, min_length=1080):
    """
    查找序列中连续不变值且长度超过阈值的区段
    
    参数:
        series: 输入序列 (np.ndarray 或 pd.Series)
        min_length: 最小连续长度 (默认1080)
        
    返回:
        zones: 区段列表，每个区段为[start, end]
    """
    # 转换为numpy数组提高效率
    if not isinstance(series, np.ndarray):
        series = np.array(series)
    
    # 标识值变化的位置
    diff = np.diff(series, prepend=np.nan)
    change_points = np.where(diff != 0)[0]
    
    # 添加序列起点和终点
    change_points = np.insert(change_points, 0, 0)
    change_points = np.append(change_points, len(series))
    
    zones = []
    
    # 遍历相邻变化点获取连续区间
    for i in range(1, len(change_points)):
        start = change_points[i-1]
        end = change_points[i] - 1  # 变化点前一个位置为区间终点
        length = end - start + 1
        
        if length >= min_length:
            # 检查区间内值是否全部相同（处理边缘情况）
            if len(np.unique(series[start:end+1])) == 1:
                zones.append([start, end])
    
    return zones
def count_zones(series):
    """
    统计序列中连续不变值且长度超过阈值的区段
    
    参数:
        series: 输入序列 (np.ndarray 或 pd.Series)
        
    返回:
        zones: 区段列表，每个区段为[start, end, length, value]
    """
    # 转换为numpy数组提高效率
    if not isinstance(series, np.ndarray):
        series = np.array(series)
    
    # 标识值变化的位置
    diff = np.diff(series, prepend=np.nan)
    change_points = np.where(diff != 0)[0]
    
    # 添加序列起点和终点
    change_points = np.insert(change_points, 0, 0)
    change_points = np.append(change_points, len(series))
    
    zones = []
    
    # 遍历相邻变化点获取连续区间
    for i in range(1, len(change_points)):
        start = change_points[i-1]
        end = change_points[i] - 1  # 变化点前一个位置为区间终点
        length = end - start + 1
        zones.append([int(start), int(end),int(length),series[start]])
    return zones

def count_constant_zones(series, min_length=1080):
    """
    统计序列中连续不变值且长度超过阈值的区段
    
    参数:
        series: 输入序列 (np.ndarray 或 pd.Series)
        
    返回:
        zones: 区段列表，每个区段为[start, end, length, value]
    """
    # 转换为numpy数组提高效率
    if not isinstance(series, np.ndarray):
        series = np.array(series)
    
    # 标识值变化的位置
    diff = np.diff(series, prepend=np.nan)
    change_points = np.where(diff != 0)[0]
    
    # 添加序列起点和终点
    change_points = np.insert(change_points, 0, 0)
    change_points = np.append(change_points, len(series))
    
    zones = []
    
    # 遍历相邻变化点获取连续区间
    for i in range(1, len(change_points)):
        start = change_points[i-1]
        end = change_points[i] - 1  # 变化点前一个位置为区间终点
        length = end - start + 1
        if length>min_length:
            zones.append([int(start), int(end),int(length),series[start]])
    return zones

def find_jump_zones(
    time_seri: np.ndarray, 
    n: int = 3, 
    m: int = 3
) -> List[Tuple[int, int, any]]:  # 修改返回类型为包含稳定值的元组
    """
    在时间序列中查找跳跃区域（数据突变后快速恢复的区域）
    
    参数:
    time_seri -- 输入时间序列（1D numpy数组）
    n -- 两个连续序列之间允许的异常长度（默认3）
    m -- 连续序列的最小长度（默认3）
    
    返回:
    jump_zones -- 跳跃区域列表，每个区域表示为元组(起始索引, 结束索引, 稳定值)
    """
    # 1. 查找所有连续的序列
    segments = []
    start_idx = 0
    current_value = time_seri[0]
    
    for i in range(1, len(time_seri)):
        # 当值发生变化时
        if time_seri[i] != current_value:
            # 检查当前序列长度是否达到最小值m
            if i - start_idx >= m:
                segments.append((start_idx, i - 1, current_value))
            
            # 开始新的序列
            start_idx = i
            current_value = time_seri[i]
    
    # 处理最后一个序列
    if len(time_seri) - start_idx >= m:
        segments.append((start_idx, len(time_seri) - 1, current_value))
    
    # 2. 查找跳跃区域
    jump_zones = []
    
    # 比较相邻的连续序列
    for i in range(len(segments) - 1):
        # 检查两个连续序列的值是否相同
        if segments[i][2] == segments[i+1][2]:
            # 计算两个序列之间的间隔长度
            gap_start = segments[i][1] + 1
            gap_end = segments[i+1][0] - 1
            
            gap_length = gap_end - gap_start + 1
            
            # 检查间隔是否在允许的异常长度内
            if gap_length > 0 and gap_length <= n:
                # 3. 记录异常区域和稳定值
                stable_value = segments[i][2]  # 获取稳定值
                jump_zones.append((gap_start, gap_end, stable_value))
    
    return jump_zones

def corrrect(standard_zf_seri,n=5,m=5):
    jump_zone_list = find_jump_zones(standard_zf_seri, n=n, m=m)
    corrected_seri = standard_zf_seri.copy()
    for start, end,stable_value in jump_zone_list:
            corrected_seri[start:end+1] = stable_value
    return corrected_seri,jump_zone_list

def correct_jump_zones(series: pd.Series, 
                      n_1: int = 5, 
                      m_1: int = 5,
                      n_2: int = 5,
                      m_2: int = 12,
                      value_threshold: int = 10,
                      ) -> pd.Series:
    """
    检测并修正时间序列中的跳跃区域（突变后快速恢复的区域）
    
    参数:
    series -- 输入时间序列（Pandas Series）
    n -- 两个连续序列之间允许的异常长度（默认3）
    m -- 连续序列的最小长度（默认12）
    value_threshold -- 值阈值，小于此值的点将被设为0（默认10）
    
    返回:
    修正后的时间序列
    """
    # 复制原始序列避免修改原数据
    # 1. 低通滤波处理
    filtered_seri = fft_lowpass(series, cutoff_freq=0.015, sampling_freq=0.2)
    # 2. 映射处理
    standard_zf_seri = vectorized_map_to_half(filtered_seri)
    
    # 3. 小于阈值的值设为0
    standard_zf_seri[standard_zf_seri < value_threshold] = 0
    corrected_seri,jump_zone_list=corrrect(standard_zf_seri,n=n_1,m=m_1)

    new_zf_seri=pd.Series(corrected_seri)
    re_corrected_seri,re_jump_zone_list=corrrect(new_zf_seri,n=n_2,m=m_2)
    
    return re_corrected_seri,re_jump_zone_list,corrected_seri,jump_zone_list,standard_zf_seri

################################################################################
# plot show 
# 分析区段的信息
################################################################################
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import matplotlib.pyplot as plt
from typing import Dict,Optional
def analyzie_zones(re_correctr_zones_df):
    plt.figure(figsize=(10, 6))
    sns.histplot(re_correctr_zones_df['length'], bins=10, kde=True)
    plt.title('Distribution of Length')
    plt.xlabel('Length')
    plt.ylabel('Frequency')
    plt.show()
def plot_time_distribution_pie(df, length_col='length', title='时间区间分布饼图', figsize=(8, 8)):
    """
    绘制时间区间分布的饼图
    
    参数:
    - df: DataFrame，包含时间长度数据
    - length_col: str，时间长度列名（默认 'length'）
    - title: str，图表标题（默认 '时间区间分布饼图'）
    - figsize: tuple，图表大小（默认 (8, 8)）
    """
    # 设置中文字体
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'KaiTi']
    plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

    # 定义区间边界（以12为单位的分钟数）
    bins = [0, 10 * 12, 30 * 12, 60 * 12, 120 * 12, 180 * 12, float('inf')]
    labels = ['<10分钟', '10-30分钟', '30-60分钟', '1-2小时', '2-3小时', '>3小时']

    # 分段
    df['time_range'] = pd.cut(df[length_col], bins=bins, labels=labels, right=False)
    time_counts = df['time_range'].value_counts()

    # 绘制饼图
    plt.figure(figsize=figsize)
    plt.pie(time_counts, labels=time_counts.index, autopct='%1.1f%%', startangle=90)
    plt.title(title)
    plt.axis('equal')  # 保证饼图是圆形
    plt.show()
def analyze_constant_zones(
    constant_zones: List[Tuple[int, int]],
    unit_scale: float = 720,
    show_plots: bool = True,
    save_path: Optional[str] = None,
    dpi: int = 120
) -> Dict:
    """
    分析连续区段长度的统计特征并可视化
    
    参数:
    ----------
    constant_zones : List[Tuple[int, int]]
        连续区段列表，每个元素为(start, end)的元组
    unit_scale : float, optional
        单位换算系数（默认720，表示将原始点数转换为小时：720点=1小时）
    show_plots : bool, optional
        是否显示可视化图表（默认True）
    save_path : str, optional
        图表保存路径（默认None不保存）
    dpi : int, optional
        保存图像的分辨率（默认120）
    
    返回:
    -------
    Dict
        包含完整统计信息的字典，包含以下键：
        - 'basic_stats': 基础统计量（均值、中位数等）
        - 'extra_stats': 扩展统计量（变异系数等）
        - 'top_zones': 最长5个区段详情
    
    示例:
    >>> zones = [(0, 719), (1000, 2500), (3000, 3500)]
    >>> results = analyze_constant_zones(zones, unit_scale=720)
    """
    # 设置中文字体
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'KaiTi']
    plt.rcParams['axes.unicode_minus'] = False

    # 计算区段长度（按单位换算）
    len_zone = [(end - start)/unit_scale for start, end,lenght,value in constant_zones]
    
    if not len_zone:
        print("未找到符合条件的连续区段")
        return {}

    # 创建数据系列
    len_series = pd.Series(len_zone, name='连续区段长度')
    
    # 基础统计分析
    stats = len_series.describe().to_dict()
    extra_stats = {
        '变异系数': stats['std'] / stats['mean'],
        '中位数差': stats['50%'] - stats['min'],
        '四分位差': stats['75%'] - stats['25%'],
        '区间总数': len(len_zone),
        '总点数': sum(len_zone)
    }
    
    # 控制台输出统计结果
    print(f"===== 连续区段长度统计 ({len(len_zone)}个区段) =====")
    print(f"最小值: {stats['min']:.2f} | 最大值: {stats['max']:.2f}")
    print(f"平均值: {stats['mean']:.2f} | 中位数: {stats['50%']:.2f}")
    print(f"标准差: {stats['std']:.2f} | 变异系数: {extra_stats['变异系数']:.3f}")
    print(f"25%分位: {stats['25%']:.2f} | 75%分位: {stats['75%']:.2f}")
    print(f"总覆盖点数: {extra_stats['总点数']:.2f}")
    
    # 可视化部分
    if show_plots:
        plt.figure(figsize=(12, 6))
        
        # 箱线图
        plt.subplot(1, 2, 1)
        sns.boxplot(y=len_series, showfliers=True)
        plt.title(f'区段长度分布 (n={len(len_zone)})')
        plt.ylabel('长度（换算单位）')
        
        # 添加统计标注
        plt.text(0.1, stats['max']*0.9, 
                f"Q1: {stats['25%']:.2f}\nQ2: {stats['50%']:.2f}\nQ3: {stats['75%']:.2f}\nAvg: {stats['mean']:.2f}",
                bbox=dict(facecolor='white', alpha=0.7))
        
        # 频数分布直方图
        plt.subplot(1, 2, 2)
        bins = np.histogram_bin_edges(len_zone, bins='auto')
        plt.hist(len_series, bins=bins, alpha=0.7, color='orange', edgecolor='black')
        
        # 标注关键分位点
        plt.axvline(stats['25%'], color='r', linestyle='--', label='25%分位')
        plt.axvline(stats['50%'], color='g', linestyle='-', label='中位数')
        plt.axvline(stats['75%'], color='b', linestyle='--', label='75%分位')
        
        plt.title('区段长度频数分布')
        plt.xlabel('长度（换算单位）')
        plt.ylabel('频数')
        plt.legend()
        
        plt.tight_layout()
        if save_path:
            plt.savefig(save_path, dpi=dpi)
        if show_plots:
            plt.show()
    
    # 长尾分析
    top5 = len_series.nlargest(5)
    top_zones = []
    for i, length in enumerate(top5):
        idx = len_zone.index(length)
        start, end,lenght,value  = constant_zones[idx]
        top_zones.append({
            'rank': i+1,
            'length': round(length, 2),
            'start': start,
            'end': end,
            'original_points': end - start
        })
    
    print("\n最长5个区段:")
    for zone in top_zones:
        print(f"第{zone['rank']}位: {zone['length']:.2f} (原始点数: {zone['original_points']}, 位置: [{zone['start']},{zone['end']}])")

    return {
        'basic_stats': stats,
        'extra_stats': extra_stats,
        'top_zones': top_zones
    }