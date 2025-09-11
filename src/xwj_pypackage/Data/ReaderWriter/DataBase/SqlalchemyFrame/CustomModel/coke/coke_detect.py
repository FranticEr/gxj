import pandas as pd
from sqlalchemy import Table,Column,String,Integer,DateTime,BOOLEAN,Float
from sqlalchemy.orm import declarative_base
Base=declarative_base()
class Coke_Detect(Base):
    __tablename__='jhzn_gxj_coke'
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    timestamp = Column(DateTime, name="timestamp")
    flag=Column(name='flag',type_=String)
    no_coke_flag=Column(name='no_coke_flag',type_=String)
    level=Column(name='level',type_=Float)
    
    
