from sqlalchemy import Column, Integer, Float, DateTime, Boolean
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class JHZNGXJDataLayerCoke(Base):
    __tablename__ = 'jhzn_gxj_data_layer_coke'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    flag = Column(Boolean, nullable=False, comment='装焦标志')
    no_coke_flag = Column(Boolean, nullable=False, comment='非装焦标志')
    start_time = Column(DateTime, nullable=False, comment='开始时间')
    end_time = Column(DateTime, nullable=False, comment='结束时间')
    start_level = Column(Float, nullable=False, comment='起始料位')
    end_level = Column(Float, nullable=False, comment='结束料位')
    time_len = Column(Float, nullable=False, comment='时间间隔分钟差')
    delta_h = Column(Float, nullable=False, comment='料位高度差（结束料位-起始料位）')
    mean_h = Column(Float, nullable=False, comment='料位平均值')
    up_speed = Column(Float, nullable=False, comment='料位上升速度')
    paij_l_mean = Column(Float, nullable=False, comment='起始和结束时间段内的平均排焦量')
    paij_num=Column(Integer, nullable=False, comment='使用的皮带号')
    zhenfu_mean = Column(Float, nullable=False, comment='平均振幅')
    zhenfu_max = Column(Float, nullable=False, comment='振幅最大值')
    zhenfu_min = Column(Float, nullable=False, comment='振幅最小值（用来规避换皮带振幅过小的情况）')
    
    def __repr__(self):
        return f"<JHZNGXJDataLayerCoke(id={self.id}, start_time={self.start_time}, end_time={self.end_time})>"