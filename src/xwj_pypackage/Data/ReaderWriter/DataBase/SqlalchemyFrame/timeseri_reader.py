from sqlalchemy.orm import base
import pandas as pd

from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.Connector import Connector
from xwj_pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.db_model_tools import get_labeled_columns
from xwj_pypackage.Data.ReaderWriter.timeseri_reader import TimeSeriReader


class SQLAlchemyTimeSeriReader(TimeSeriReader):
    def __init__(self,conn:Connector,db_model:base,time_column='timestamp'):
        super().__init__()
        self.conn=conn
        self.db_model=db_model
        self.time_column=time_column
    def set_connector(self,conn):
        self.conn=conn
        return self.conn
    def read_seri(self,start_time,end_time):
        time_column=getattr(self.db_model,self.time_column)
        session=self.conn.get_new_session()
        query=session.query(*get_labeled_columns(self.db_model)).filter(time_column.between(start_time,end_time))
        df=pd.read_sql(query.statement,self.conn.get_engine())
        session.close()
        return df
    
    def read_time_column(self):
        time_column=getattr(self.db_model,self.time_column)
        query=self.conn.get_new_session().query(time_column)
        df=pd.read_sql(query.statement,self.conn.get_engine())
        return df
