
import pandas as pd

def split_into_segments(coke_detect_result_df):
    '''
    coke_detect_result_df:pd.Dataframe
        - id
        - timestamp
        - flag:"1","0"
        - no_coke_flag:"1","0"
        - level
    算法：
        1. 根据flag,no_coke_flag 添加新列：classes
            - flag=="1",no_coke_flag=="0" 为0
            - flag=="0",no_coke_flag=="1" 为1
            - 其他为 -1
        2. 根据classes 进行group,创建分组标识（连续相同classes为一组）
        3. 将classes为0或1的 的表作为元素添加到segment_list中
    '''
    # 创建新列classes
    coke_detect_result_df['classes'] = -1
    coke_detect_result_df.loc[(coke_detect_result_df['flag'] == "1") & 
                              (coke_detect_result_df['no_coke_flag'] == "0"), 'classes'] = 0
    coke_detect_result_df.loc[(coke_detect_result_df['flag'] == "0") & 
                              (coke_detect_result_df['no_coke_flag'] == "1"), 'classes'] = 1
    
    # 创建分组标识（连续相同classes为一组）
    coke_detect_result_df['group'] = (coke_detect_result_df['classes'] != 
                                      coke_detect_result_df['classes'].shift(1)).cumsum()
    
    # 筛选有效分组并添加到结果列表
    segment_list = []
    for _, group_df in coke_detect_result_df.groupby('group'):
        if group_df['classes'].iloc[0] in (0, 1)and len(group_df) > 1:
            segment_list.append(group_df.drop(columns=['group']))
    return segment_list

def get_segment_time_info(segment):
    '''
    segment:
        - id
        - timestamp
        - flag:"1","0"
        - no_coke_flag:"1","0"
        - level
        - classes:0,1,-1
    '''
    segment['timestamp']=pd.to_datetime(segment['timestamp'])
    start_time=segment['timestamp'].min()
    end_time=segment['timestamp'].max()

    time_len=end_time-start_time
    time_info={
        'start_time':start_time,
        'end_time':end_time,
        'time_len':time_len.total_seconds()
    }
    return time_info
def get_liaowei_info(segment):
    info=get_segment_time_info(segment)
    '''
    segment: pd.DataFrame
        - timestamp
        - flag:"1","0"
        - no_coke_flag:"1","0"
        - level
        - classes:0,1,-1
    infor:dict
        - start_time
        - end_time
        - time_len
    过程：
        start_level:start_time对应的的level
        end_level:end_time对应的level
        delta_h:end_level-start_level
        mean_h: level的均值
        up_speed:delta_h/info['time_len']
    '''
    # 获取基础时间信息
    info = get_segment_time_info(segment)
    
    # 获取开始和结束液位
    start_level = segment[segment['timestamp'] == info['start_time']]['level'].values[0]
    end_level = segment[segment['timestamp'] == info['end_time']]['level'].values[0]
    
    # 计算液位差
    delta_h = end_level - start_level
    
    # 计算平均液位
    mean_h = segment['level'].mean()
    
    # 将时间差转换为分钟 (处理类型兼容问题)
    time_len_minutes = info['time_len']/ 60
    
    # 计算上升速度 (米/分钟)
    up_speed = delta_h / time_len_minutes
    info['start_level']=start_level
    info['end_level']=end_level
    info['delta_h']=delta_h
    info['mean_h']=mean_h
    info['up_speed']=up_speed
    info['flag']=segment.iloc[0]['flag']
    info['no_coke_flag']=segment.iloc[0]['no_coke_flag']
    # 构建结果字典
    return info
    # return info