from pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.timeseri_reader import TimeSeriReader
from pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.Connector import Connector
from sqlalchemy.orm import base
import pandas as pd
from pypackage.Data.ReaderWriter.DataBase.SqlalchemyFrame.tools import get_labeled_columns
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
        query=self.conn.get_new_session().query(*get_labeled_columns(self.db_model)).filter(time_column.between(start_time,end_time))
        df=pd.read_sql(query.statement,self.conn.get_engine())
        return df
    def read_time_column(self):
        time_column=getattr(self.db_model,self.time_column)
        query=self.conn.get_new_session().query(time_column)
        df=pd.read_sql(query.statement,self.conn.get_engine())
        return df



