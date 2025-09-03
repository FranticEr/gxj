from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.CustomModel.paij_t_task.sqlalchemy_model import GxjAdd,GxjOtherHistory,GXJPaijTPredict
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.CustomConnector.mysql_connector import MySQLConnector
from datetime import datetime,timedelta
import pandas as pd
from sqlalchemy import func
import pytz  #
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.timeseri_reader import TimeSeriReader

class GxjAddReader(TimeSeriReader):
    def __init__(self,conn:MySQLConnector):
        super().__init__()
        self.conn=conn
    def set_connector(self,conn):
        self.conn=conn
        return self.conn
    def read_seri(self,start_time,end_time):
        query=self.conn.get_new_session().query(GxjAdd).filter(GxjAdd.timestamp.between(start_time,end_time))
        df=pd.read_sql(query.statement,self.conn.get_engine())
        return df

class MySQL_DataSource:
    def __init__(self, host, port, user, password, database,verbose=False):
        self.connector = MySQLConnector(host, port, user, password, database)
        self.verbose=verbose
    
    def _get_fresh_session(self):
        """创建新的临时会话"""
        return self.connector.Session()

    def get_add_df(self, start_time, end_time,tz= pytz.timezone('Asia/Shanghai')):
        if self.verbose:
            print('MySQL_DataSource get_add_df')
        if start_time.tzinfo is None:
            start_time = tz.localize(start_time)
        else:
            start_time = start_time.astimezone(tz)
            
        if end_time.tzinfo is None:
            end_time = tz.localize(end_time)
        else:
            end_time = end_time.astimezone(tz)
        session = self._get_fresh_session()
        try:
            query = session.query(GxjAdd).filter(
                GxjAdd.timestamp.between(start_time, end_time)
            )
            # 直接返回DF，不存储为实例变量（避免旧数据问题）
            return pd.read_sql_query(query.statement, self.connector.engine)
        finally:
            session.close()  # 确保关闭临时会话
    def get_history_df(self,start_time,end_time,tz= pytz.timezone('Asia/Shanghai')):
        if self.verbose:
            print('MySQL_DataSource')
            print('get_history_df')
        if start_time.tzinfo is None:
            start_time = tz.localize(start_time)
        else:
            start_time = start_time.astimezone(tz)
            
        if end_time.tzinfo is None:
            end_time = tz.localize(end_time)
        else:
            end_time = end_time.astimezone(tz)
        session = self._get_fresh_session()
        try:
            query = session.query(GxjOtherHistory).filter(
                GxjOtherHistory.timestamp.between(start_time, end_time)
            )
            # 直接返回DF，不存储为实例变量（避免旧数据问题）
            return pd.read_sql_query(query.statement, self.connector.engine)
        finally:
            session.close()  # 确保关闭临时会话

    # 其他方法使用相同模式
    def get_last_add_time(self):
        if self.verbose:
            print('MySQL_DataSource get_last_add_time')
        session = self._get_fresh_session()
        try:
            return session.query(func.max(GxjAdd.timestamp)).scalar()
        finally:
            session.close()
    # 其他方法使用相同模式
    def get_last_history_time(self):
        if self.verbose:
            print('MySQL_DataSource get_last_history_time')
        session = self._get_fresh_session()
        try:
            return session.query(func.max(GxjOtherHistory.timestamp)).scalar()
        finally:
            session.close()
    
    def get_last_times(self):
        if self.verbose:
            print('MySQL_DataSource get_last_times')
        # 使用单个会话获取两个时间
        session = self._get_fresh_session()
        try:
            last_add = session.query(func.max(GxjAdd.timestamp)).scalar()
            last_hist = session.query(func.max(GxjOtherHistory.timestamp)).scalar()
            return {'last_add_time': last_add, 'last_history_time': last_hist}
        finally:
            session.close()

class MySQL_DataStore:
    def __init__(self,host, port, user, password, database,verbose=False):
        self.connector=MySQLConnector(host, port, user, password, database)
        self.verbose=verbose
    def _get_fresh_session(self):
        """创建新的临时会话"""
        return self.connector.Session()
    def write_predict(self, df):
        """
        将 DataFrame 数据追加到预测结果表中
        
        参数:
            df: pandas DataFrame，包含预测结果数据
        """
        if self.verbose:
            print('MySQL_DataStore')
            print('write_predict')
        
        try:
            # 1. 验证 DataFrame 结构
            required_columns = ['task_time', 'model_name', 'now_time', 'predict_result', 'predict_timestamp']
            if not all(col in df.columns for col in required_columns):
                missing = [col for col in required_columns if col not in df.columns]
                raise ValueError(f"DataFrame 缺少必要的列: {missing}")
            
            # 2. 处理时间类型转换
            datetime_cols = ['task_time', 'now_time', 'predict_timestamp']
            for col in datetime_cols:
                if col in df.columns and not pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = pd.to_datetime(df[col], errors='coerce')
            
            # 3. 准备批量插入数据
            records = df[required_columns].to_dict('records')
            
            # 4. 执行批量插入
            self.connector.session.bulk_insert_mappings(GXJPaijTPredict, records)
            
            # 5. 提交事务
            self.connector.session.commit()
        
            print(f"成功插入 {len(records)} 条记录")
            return True
        
        except Exception as e:
            # 回滚事务
            self.connector.session.rollback()
            print(f"写入失败: {str(e)}")
            return False
    def read_predict(self,start_time,end_time):
        if self.verbose:
            print('MySQL_DataStore')
            print('read_predict')
        session = self._get_fresh_session()
        query=session.query(GXJPaijTPredict).filter(GXJPaijTPredict.task_time.between(start_time,end_time))
        self.predict_df=pd.read_sql_query(query.statement,self.connector.engine)
        return self.predict_df
        pass

class HistoryReader:
    def read_history(self,start_time,end_time):
        pass
    def read_last_history(self,timedelta):
        pass

class PaijPredictHistoryReader_DB(HistoryReader):
    def __init__(self,db_store:MySQL_DataStore,
                 columns:list=['predict_result'],
                 time_column='predict_timestamp',last_timedelta=timedelta(hours=5)):
        self.db_store=db_store
        self.time_column=time_column
        columns.append(time_column)
        self.columns=columns
        self.last_timedelta=last_timedelta
    def read_history(self, start_time, end_time):
        predict_history_df=self.db_store.read_predict(start_time,end_time)
        return predict_history_df
    
    def read_last_history(self):
        end_time=datetime.now()
        start_time=end_time-self.last_timedelta
        return self.read_history(start_time,end_time)
        
class PaijTHistoryReader_DB(HistoryReader):
    def __init__(self,db_source:MySQL_DataSource,
                 columns:list=['p aij_t'],
                 time_column='timestamp',last_timedelta=timedelta(hours=5)):
        self.db_source=db_source
        self.time_column=time_column
        columns.append(time_column)
        self.columns=columns
        self.last_timedelta=last_timedelta
    def read_history(self, start_time, end_time):
        add_history_df=self.db_source.get_add_df(start_time,end_time)
        
        add_history_df[self.time_column]=pd.to_datetime(add_history_df[self.time_column])

        history_seri=add_history_df[self.columns]
        
        return history_seri
    
    def read_last_history(self):
        end_time=datetime.now()
        start_time=end_time-self.last_timedelta
        return self.read_history(start_time,end_time)

    def read_sample(self):
        last_time=min(self.db_source.get_last_add_time(),self.db_source.get_last_history_time())
        last_time=pd.to_datetime(last_time)
        sample_timedelta=timedelta(seconds=1)*60*120*2
        end_time=last_time
        start_time=end_time-sample_timedelta
        sample_df=self.db_source.get_add_df(start_time,end_time)
        return sample_df

from  xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.CustomOpreater.model_tools import *
class Table_Reader:
    def get_all(self):
        pass
    def get_df_from_timezone(self,start_time,end_time):
        pass
    def get_last(self,timedelta=timedelta(hours=5)):
        pass
    
class Add_Table_Reader(Table_Reader):
    def __init__(self, host, port, user, password, database,verbose=False):
        self.connector = MySQLConnector(host, port, user, password, database)
        self.verbose=verbose
    def _get_fresh_session(self):
        """创建新的临时会话"""
        return self.connector.Session()
    def get_all():
        pass
    def get_df_from_timezone(self, start_time, end_time):
        session=self._get_fresh_session()
        df=get_df_from_db_by_timezone(session=session,sqlalchemy_model=GxjAdd,start_time=start_time,end_time=end_time,time_column='timestamp')
        return df
    
    def get_last(self, time_len=timedelta(hours=5)):
        end_time=datetime.time.now()
        start_time=end_time-time_len
        return self.get_df_from_timezone(start_time=start_time,end_time=end_time)
    
class Read_db_Table_by_time(Table_Reader):
    def __init__(self, host, port, user, password, database,db_model,time_column='timestamp',verbose=False):
        self.connector = MySQLConnector(host, port, user, password, database)
        self.verbose=verbose 
        self.db_model=db_model
        self.time_column=time_column
    def _get_fresh_session(self):
        """创建新的临时会话"""
        return self.connector.Session()
    def get_all(self):
        session=self._get_fresh_session()
        df=get_df_all(session=session,sqlalchemy_model=self.db_model)
        pass

    def get_df_from_timezone(self, start_time, end_time):
        session=self._get_fresh_session()
        df=get_df_from_db_by_timezone(session=session,
                                      sqlalchemy_model=self.db_model,start_time=start_time,end_time=end_time,time_column=self.time_column)
        return df
    def get_last(self, time_len=timedelta(hours=5)):
        end_time=datetime.now()
        start_time=end_time-time_len
        return self.get_df_from_timezone(start_time=start_time,end_time=end_time)


