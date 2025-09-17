import pandas as pd
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.timeseri_reader import SQLAlchemyTimeSeriReader
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.CustomModel.qg_tables import GxjOtherHistory
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.CustomModel.coke.coke_detect import Coke_Detect

class CokeDetect_to_DataLayer:
    '''
    
    '''
    def __init__(self,
                 coke_db_conn,
                 other_history_conn):
        self.coke_detect_reader=SQLAlchemyTimeSeriReader(coke_db_conn,Coke_Detect)
        self.other_history_reader=SQLAlchemyTimeSeriReader(other_history_conn,GxjOtherHistory)
    def read_coke_result_df(self,start_time,end_time):
        return self.coke_detect_reader.read_seri(start_time=start_time,
                                                 end_time=end_time)
    def read_other_history_df(self,start_time,end_time):
        return self.other_history_reader.read_seri(start_time,end_time)
    
    def get_coke_params(self,start_time,end_time):

        '''
        1. split_into_segments
        2. get_liaowei_info
        3. append_zhenfu_info
        '''
        # 读取 数据
        coke_detect_result_df=self.read_coke_result_df(start_time,end_time)
        # 分割数据
        segments=split_into_segments(coke_detect_result_df)
        info_list=[]
        # 第一次for 循环：处理分割后的子表
        for segment in segments:
            liaowei_info=get_liaowei_info(segment)
            info_list.append(liaowei_info)
        info_list=self.append_zhenfu_info(info_list)
        return info_list
    def get_coke_params_df(self,start_time,end_time):
        coke_result_df=pd.DataFrame(self.get_coke_params(start_time,end_time))
        return coke_result_df
    
    def append_zhenfu_info(self,info_list):
        new_info_list=[]
        # 第二次 for 循环
        for info in info_list:
            df=self.other_history_reader.read_seri(start_time=info['start_time'],
                                    end_time=info['end_time'])
            history_info=get_history_info(df)
            info['zhenfu_max']=history_info['zhenfu_max']
            info['zhenfu_min']=history_info['zhenfu_min']
            info['zhenfu_mean']=history_info['zhenfu_mean']
            info['paij_l_mean']=history_info['paij_l_mean']
            info['paij_num']=history_info['paij_num']
            new_info_list.append(info)
        print(new_info_list[0])
        return new_info_list
# ####################################################################################
# Deamo
# ####################################################################################
# data_source_db_config={
#                 'host':'192.168.10.54',  # 确保是IP地址或可解析的主机名
#                 'port':3307,            # 默认MySQL端口
#                 'user':'root',
#                 'password':"Abcd@123",  # 包含特殊字符的密码
#                 'database':'jhzn_test'
#             }
# predict_store_db_config={
#         'host':'192.168.10.36',  # 确保是IP地址或可解析的主机名
#         'port':3306,            # 默认MySQL端口
#         'user':'jhzn_app',
#         'password':"R6Zwx7BnBf2W3Wnk",  # 包含特殊字符的密码
#         'database':'jhzn_app'
# }
# local_db_config={
#                 'host':'127.0.0.1',  # 确保是IP地址或可解析的主机名
#                 'port':3306,            # 默认MySQL端口
#                 'user':'root',
#                 'password':"77885566",  # 包含特殊字符的密码
#                 'database':'app'
#             }
# predict_db=MySQLConnector(**predict_store_db_config)
# local_db=MySQLConnector(**local_db_config)
# sourc_db=MySQLConnector(**data_source_db_config)
# c2d=CokeDetect_to_DataLayer(coke_db_conn=predict_db,other_history_conn=sourc_db)
# start_time=datetime(2025, 6, 20, 20, 0, 0)
# end_time=datetime(2025, 6, 21, 20, 0, 0)
# data_layer_df=c2d.get_coke_params_df(start_time,end_time)
# data_layer_df.to_sql('jhzn_gxj_data_layer_coke',con=local_db.engine,if_exists='append',index=False)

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
    time_len_minutes = info['time_len']/ 60# 分钟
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
import pandas as pd
def get_history_info(history_df):
    history_df.zhenfu=history_df.zhenfu.astype(float)
    history_df.timestamp = pd.to_datetime(history_df.timestamp, format='%Y-%m-%d %H:%M:%S')
    paij_l_mean=history_df['paij_l'].mean()
    paij_01_mean=history_df['paij_01'].mean()
    paij_02_mean=history_df['paij_02'].mean()
    paij_num=0 if paij_01_mean>paij_02_mean else 1
    zhenfu_max=history_df['zhenfu'].max()
    zhenfu_min=history_df['zhenfu'].min()
    zhenfu_mean=history_df['zhenfu'].mean()

    return {'zhenfu_mean':zhenfu_mean,"zhenfu_min":zhenfu_min,"zhenfu_max":zhenfu_max,"paij_l_mean":paij_l_mean,'paij_01_mean':paij_01_mean,'paij_02_mean':paij_02_mean,'paij_num':paij_num}