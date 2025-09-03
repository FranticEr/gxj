# TuijiaoJihua Model
import pandas as pd
from sqlalchemy import Table,Column,String,Integer,DateTime
from sqlalchemy.orm import declarative_base
Base=declarative_base()
class TuijiaoJihua(Base):
    __tablename__='jhzn_tjjh'
    id=Column(name='id',type_=Integer,primary_key=True,autoincrement=True)
    luhao=Column(type_=Integer,name='luhao')
    banzu=Column(type_=String(255),name='banzu')
    shangcizhuangmei_time=Column(type_=DateTime,name='shangcizhuangmei_time')
    jiejiao_time=Column(type_=String(255),name='jiejiao_time')
    jihuatuijiao_time=Column(type_=DateTime,name='jihuatuijiao_time')
    timestamp=Column(type_=DateTime,name='timestamp')