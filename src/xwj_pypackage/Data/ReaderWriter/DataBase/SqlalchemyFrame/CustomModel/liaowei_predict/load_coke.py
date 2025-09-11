from sqlalchemy import Column, Integer, DateTime, Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JHZN_GXJ_Load_Coke(Base):
    """
    焦化厂高线焦炭装载数据模型
    
    字段说明：
    id - 主键（自增）
    start_time - 装载开始时间
    end_time - 装载结束时间
    liaowei_start - 料位起始值
    liaowei_end - 料位结束值
    liaowei_mean - 料位平均值
    liaowei_median - 料位中位值
    liaowei_up_speed - 料位上升速度
    duration_second - 装载持续时间(秒)
    delta_h - 料位高度变化
    paij_l_mean - 排焦量平均值
    zhenfu_mean - 振幅平均值
    zhenfu_max - 振幅最大值
    zhenfu_min - 振幅最小值
    """
    __tablename__ = 'jhzn_gxj_load_coke'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    liaowei_start = Column(Float)
    liaowei_end = Column(Float)
    liaowei_mean = Column(Float)
    liaowei_median = Column(Float)
    liaowei_up_speed = Column(Float)
    duration_second = Column(Float)
    delta_h = Column(Float)
    paij_l_mean = Column(Float)
    zhenfu_mean = Column(Float)
    zhenfu_max = Column(Float)
    zhenfu_min = Column(Float)