from datetime import datetime,timedelta
def get_timezone_by_start_len(start_time,time_len=timedelta(hours=5)):
    end_time=start_time+time_len
    return start_time,end_time
    pass
def get_timezone_by_end_len(end_time,time_len=timedelta(hours=5)):
    start_time=end_time-time_len
    return start_time,end_time
    pass

def get_last_time_zone(time_len=timedelta(hours=5)):    
    end_time=datetime.now()
    start_time=end_time-time_len
    return start_time,end_time

def relative_time_windows(total_duration, window_size, step_size):
    """
    生成相对时间窗口的生成器
    
    参数:
    total_duration: 总时间长度 (timedelta)
    window_size: 时间窗口大小 (timedelta)
    step_size: 窗口移动步长 (timedelta)
    
    返回:
    生成器，每次产生一个时间窗口的 (start_offset, end_offset) 元组
    """
    current_offset = timedelta(0)
    while current_offset + window_size <= total_duration:
        yield (current_offset, current_offset + window_size)
        current_offset += step_size

def absolute_time_windows(start_time, end_time, window_size, step_size):
    """
    生成绝对时间窗口的生成器
    
    参数:
    start_time: 起始时间 (datetime)
    end_time: 结束时间 (datetime)
    window_size: 时间窗口大小 (timedelta)
    step_size: 窗口移动步长 (timedelta)
    
    返回:
    生成器，每次产生一个时间窗口的 (window_start, window_end) 元组
    """
    total_duration = end_time - start_time
    
    for start_offset, end_offset in relative_time_windows(total_duration, window_size, step_size):
        window_start = start_time + start_offset
        window_end = start_time + end_offset
        yield (window_start, window_end)