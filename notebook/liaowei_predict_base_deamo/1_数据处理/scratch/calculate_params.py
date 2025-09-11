import pandas as pd
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.timeseri_reader import SQLAlchemyTimeSeriReader
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.CustomModel.qg_tables import GxjOtherHistory
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.CustomModel.coke.coke_detect import Coke_Detect
from xwj_pypackage.Data.DataFrameProcesser.CustomProcesser.liaowei_predict_task.coke_detect import get_liaowei_info,split_into_segments
from xwj_pypackage.Data.DataFrameProcesser.CustomProcesser.liaowei_predict_task.other_history_df import get_history_info
class CokeDetect_to_DataLayer:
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
        coke_detect_result_df=self.read_coke_result_df(start_time,end_time)
        segments=split_into_segments(coke_detect_result_df)
        info_list=[]
        for segment in segments:
            liaowei_info=get_liaowei_info(segment)
            info_list.append(liaowei_info)
        info_list=self.append_zhenfu_info(info_list)
        return info_list
    def get_coke_params_df(self,start_time,end_time):
        # column_map={
        #     'coke_flag':'flag',
        #     'time_diff_minutes':'time_len',
        #     'level_diff':"delta_h",
        #     'avg_level':"mean_h",
        #     'level_rise_rate':'up_speed',
        #     'avg_coke_discharge':'paij_l_mean',
        #     'avg_amplitude':'zhenfu_mean',
        #     'max_amplitude':'zhenfu_max',
        #     'min_amplitude':'zhenfu_min'
        # }
        # re_column_map={v:k for k,v in column_map.items()}
        coke_result_df=pd.DataFrame(self.get_coke_params(start_time,end_time))
        # coke_result_df=coke_result_df.rename(columns=re_column_map)
        return coke_result_df
    def append_zhenfu_info(self,info_list):
        new_info_list=[]
        for info in info_list:
            df=self.other_history_reader.read_seri(start_time=info['start_time'],
                                    end_time=info['end_time'])
            history_info=get_history_info(df)
            info['zhenfu_max']=history_info['zhenfu_max']
            info['zhenfu_min']=history_info['zhenfu_min']
            info['zhenfu_mean']=history_info['zhenfu_mean']
            info['paij_l_mean']=history_info['paij_l_mean']
            new_info_list.append(info)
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