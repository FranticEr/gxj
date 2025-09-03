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