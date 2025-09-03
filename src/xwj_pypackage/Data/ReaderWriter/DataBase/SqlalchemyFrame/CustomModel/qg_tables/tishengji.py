# Tishengji Model
import pandas as pd
from sqlalchemy import Table,Column,String,Integer,DateTime,BOOLEAN
from sqlalchemy.orm import declarative_base
Base=declarative_base()
class Tishengji(Base):
    __tablename__='jhzn_gxj_tishengji'
    id=Column(name='id',type_=Integer,primary_key=True,autoincrement=True)
    load_coke_1=Column(name='_GXJ_C068',type_=String(255))
    load_coke_2=Column(name='_GXJ_C069',type_=String(255))
    timestamp=Column(type_=DateTime,name='timestamp')
