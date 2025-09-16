from sqlalchemy import Column, Integer, DateTime, Float,DOUBLE,BIGINT
from sqlalchemy.ext.declarative import declarative_base
Base = declarative_base()
class JHZN_GXJ_predict_h_raw(Base):
    """
    料位预测
    """
    __tablename__ = 'predict_h_raw'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(name='timestamp',type_=DateTime)
    task_num = Column(name='task_num',type_=BIGINT)
    zhenfu = Column(name='zhenfu',type_=DOUBLE)
    
    zhenfu_cumsum=Column(name='zhenfu_cumsum',type_=DOUBLE)
    
    up_h = Column(name='up_h',type_=DOUBLE)
    down_speed = Column(name='down_speed',type_=DOUBLE)
    coke_h = Column(name='coke_h',type_=DOUBLE)
    
    liaowei = Column(name='liaowei',type_=DOUBLE)
    predict_h = Column(name="predict_h",type_=DOUBLE)
    predict_h_correct = Column(name='predict_h_correct',type_=DOUBLE)
    correct_down_speed = Column(name='correct_down_speed',type_=DOUBLE)