from sqlalchemy.ext.hybrid import hybrid_property
import pandas as pd
from sqlalchemy import Table,Column,String,Integer,DateTime,BOOLEAN,Float,Boolean
from sqlalchemy import func
from sqlalchemy.orm import declarative_base
Base=declarative_base()
class GxjOtherHistory(Base):
    __tablename__ = "jhzn_gxj_others_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    liaowei = Column(Float, name="GXJ_B0036")
    paij_t_01 = Column(Float, name="GXJ_A047")
    paij_t_02 = Column(Float, name="GXJ_A048")
    paij_01 = Column(Float, name="GXJ_A045")
    paij_02 = Column(Float, name="GXJ_A046")
    # coke_flag = Column(Integer, name="coke_flag")
    fjckyl = Column(Float, name="GXJ_A014")
    fjrkyl = Column(Float, name="GXJ_A015")
    xhf = Column(Float, name="GXJ_B0053")
    kdll = Column(Float, name="GXJ_A011")
    GXJ_XHFJ_GD = Column(Float, name="GXJ_XHFJ_GD")
    zhenfu = Column(Integer, name="GXJ_ZDGLQ_GD")
    p6 = Column(Float, name="GXJ_A040")
    p5 = Column(Float, name="GXJ_A058")
    signal_xhf = Column(Boolean, name="_GXJ_C075")
    signal_kd = Column(Boolean, name="_GXJ_C076")
    signal_zf = Column(Boolean, name="_GXJ_C074")
    t6 = Column(Float, name="GXJ_A039")
    timestamp = Column(DateTime, name="timestamp")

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