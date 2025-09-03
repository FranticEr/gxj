import pandas as pd
def get_history_info(history_df):
    history_df.zhenfu=history_df.zhenfu.astype(float)
    history_df.timestamp=pd.to_datetime(history_df.timestamp)
    paij_l_mean=history_df['paij_l'].mean()
    paij_01_mean=history_df['paij_01'].mean()
    paij_02_mean=history_df['paij_02'].mean()
    paij_num=0 if paij_01_mean>paij_02_mean else 1
    zhenfu_max=history_df['zhenfu'].max()
    zhenfu_min=history_df['zhenfu'].min()
    zhenfu_mean=history_df['zhenfu'].mean()

    return {'zhenfu_mean':zhenfu_mean,"zhenfu_min":zhenfu_min,"zhenfu_max":zhenfu_max,"paij_l_mean":paij_l_mean,'paij_01_mean':paij_01_mean,'paij_02_mean':paij_02_mean,'paij_num':paij_num}