import pandas as pd
from sqlalchemy import Table,Column,String,Integer,DateTime,BOOLEAN,Float,func
from sqlalchemy.orm import declarative_base
from sqlalchemy.ext.hybrid import hybrid_property

Base=declarative_base()
class GxjAdd(Base):
    __tablename__ = "jhzn_gxj_add"
    __table_args__ = {
        'comment': '干熄炉状态2',
        'extend_existing': True  # 防止映射时出现"表已存在"的警告
    }
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 类变量（非数据库字段）
    freq = 5
    sensor_table = True

    # 数据库字段定义
    co = Column('GXJ_A005', Float, comment='一氧化碳')
    co2 = Column('GXJ_A004', Float, comment='二氧化碳')
    h2 = Column('GXJ_A006', Float, comment='氢气')
    kdll = Column('GXJ_B0033', Float, comment='空气导入流量')
    ycsyl = Column('GXJ_A058', Float, comment='预存室压力')
    ptll = Column('GXJ_B0038', Float, comment='旁通流量')
    fangsan_ll = Column('GXJ_B0105', Float, comment='放散流量')
    fsfkd = Column('GXJ_B0045', Float, comment='放散阀开度')
    xhf = Column('GXJ_B0053', Float, comment='循环风流量')
    liaowei = Column('GXJ_B0036', Float, comment='干熄炉料位')
    zqll = Column('GXJ_A059', Float, comment='蒸汽流量')
    ptkd = Column('GXJ_B0040', Float, comment='旁通开度')
    fjckyl = Column('GXJ_A014', Float, comment='风机出口压力')
    fjrkyl = Column('GXJ_A015', Float, comment='风机入口压力')
    paij_t_01 = Column('GXJ_A047', Float, comment='排焦温度1')
    paij_t_02 = Column('GXJ_A048', Float, comment='排焦温度2')
    paij_01 = Column('GXJ_A045', Float, comment='排焦量1')
    paij_02 = Column('GXJ_A046', Float, comment='排焦量2')
    T2 = Column('GXJ_A016', Float, comment='T2')
    T4_1 = Column('GXJ_A065', Float, comment='T4温度A')
    T4_2 = Column('GXJ_A066', Float, comment='T4温度B')
    T4_3 = Column('GXJ_A067', Float, comment='T4温度C')
    T4_4 = Column('GXJ_A068', Float, comment='T4温度D')
    T4_5 = Column('GXJ_A069', Float, comment='T4温度E')
    T4_6 = Column('GXJ_A070', Float, comment='T4温度F')
    T4_7 = Column('GXJ_A071', Float, comment='T4温度G')
    T4_8 = Column('GXJ_A072', Float, comment='T4温度H')
    T3_1 = Column('GXJ_A073', Float, comment='T3温度A')
    T3_2 = Column('GXJ_A074', Float, comment='T3温度B')
    T3_3 = Column('GXJ_A075', Float, comment='T3温度C')
    T3_4 = Column('GXJ_A076', Float, comment='T3温度D')
    T3_5 = Column('GXJ_A077', Float, comment='T3温度E')
    T3_6 = Column('GXJ_A078', Float, comment='T3温度F')
    T3_7 = Column('GXJ_A079', Float, comment='T3温度G')
    T3_8 = Column('GXJ_A080', Float, comment='T3温度H')
    T5 = Column('GXJ_T5WD', Float, comment='T5')
    timestamp = Column('timestamp', String(20), comment='时间戳')
    ZJLSXS = Column('ZJLSXS', Integer, comment='装焦罐数')
    _GXJ_C073 = Column('_GXJ_C073', Float, comment='除氧器液位')
    GXJ_A062 = Column('GXJ_A062', Float, comment='锅炉汽包液位B')
    GXJ_A063 = Column('GXJ_A063', Float, comment='锅炉入口温度')
    GXJ_A064 = Column('GXJ_A064', Float, comment='锅炉出口温度')
    GXJ_ZDGLQZF = Column('GXJ_ZDGLQZF', Float, comment='振幅')
    @hybrid_property
    def paij_t(self):
        'paij_t'
        return min(self.paij_t_01,self.paij_02)
    @paij_t.expression
    def paij_t(cls):
        return func.least(cls.paij_t_01, cls.paij_t_02).label('paij_t')
    @hybrid_property
    def paij_l(self):
        'paij_l'
        return self.paij_01+self.paij_02
    @paij_l.expression
    def paij_l(cls):
        return (cls.paij_01 + cls.paij_02).label('paij_l')