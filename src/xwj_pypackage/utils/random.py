import random
def get_zone(max_len,zone_len=None,sample_len_max=None,sample_len_min=None,is_random=False,random_len=False,start=0,verbose=False):
    if random_len:
        zone_len=random.randint(sample_len_min, sample_len_max)
        pass
    else:
        zone_len=zone_len
        pass

    if is_random:
        start=random.randint(0,max_len-zone_len)
    else:
        start=start

    
    end=start+zone_len
    zone=[start,end]
    if verbose:
        print(f'is_random:{is_random},start:{start},end:{end}')
    return zone
# from datetime import datetime,timedelta
# def get_time_zone(time_zone,zone_len=None,sample_len_max=None,sample_len_min=None,is_random=False,random_len=False,start:datetime=None,verbose=False):
    
#     if random_len:
#         zone_len=
#         pass
#     else:
#         zone_len=zone_len
#         pass

#     if is_random:
#         start=#随机设为time_zone的随机时间点
#     else:
#         if start is None:
#             start=#设为time_zone的起始时间点
#         start=start

    
#     end=start+zone_len
#     zone=[start,end]
#     if verbose:
#         print(f'is_random:{is_random},start:{start},end:{end}')
#     return zone
from datetime import datetime, timedelta
import random

def get_time_zone(time_zone, zone_len=None, sample_len_max=None, sample_len_min=None, is_random=False, random_len=False, start: datetime = None, verbose=False):
    """
    生成时间区间 [start, end]，基于给定约束条件。

    参数:
        time_zone: 包含时间范围的起始和结束时间:[start:datetim,end:datetime]。
        zone_len: 区间长度（timedelta 对象）。若 `random_len=True`，此参数可忽略。
        sample_len_max: 当 `random_len=True` 时，随机长度的最大值（单位：秒）。
        sample_len_min: 当 `random_len=True` 时，随机长度的最小值（单位：秒）。
        is_random: 是否随机选择起始时间点（在 `time_zone` 范围内）。
        random_len: 是否随机生成 `zone_len`（需配合 `sample_len_min` 和 `sample_len_max`）。
        start: 用户指定的起始时间点（若 `is_random=False` 且未提供，则设为 `time_zone.start`）。
        verbose: 是否打印调试信息。

    返回:
        zone: 列表 [start, end]，其中 `start` 和 `end` 是 datetime 对象。
    """

    # 处理 zone_len 的随机生成
    if random_len:
        if sample_len_min is None or sample_len_max is None:
            raise ValueError("sample_len_min and sample_len_max are required when random_len=True")
        zone_len_seconds = random.uniform(sample_len_min, sample_len_max)
        zone_len = timedelta(seconds=zone_len_seconds)
    else:
        # 假设 zone_len 已提供为 timedelta 对象
        pass

    # 处理起始时间点的随机选择
    if is_random:
        total_seconds = (time_zone[1] - time_zone[0]).total_seconds()
        random_seconds = random.uniform(0, total_seconds)
        start = time_zone[0] + timedelta(seconds=random_seconds)
    else:
        if start is None:
            start = time_zone[0]

    # 计算结束时间点
    end = start + zone_len

    # 打印调试信息
    if verbose:
        print(f'time_zone:{time_zone[0]}-{time_zone[1]},is_random: {is_random}, start: {start}, end: {end}')

    return [start, end]