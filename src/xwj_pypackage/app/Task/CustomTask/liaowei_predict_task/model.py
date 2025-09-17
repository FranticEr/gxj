from xwj_pypackage.Data.DataFrameProcesser.CustomProcesser.liaowei_predict_task.tisehngji_df import detect_jump_up_events,add_coke_event_count
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
def calculate_mse_loss(df, col1, col2, reduction='mean'):
    """
    计算两列之间的均方误差（MSE Loss）
    
    参数:
    df : pandas.DataFrame
        包含需要计算的两列的DataFrame
    col1 : str
        第一列的名称（可以是真实值或预测值）
    col2 : str
        第二列的名称（对应预测值或真实值）
    reduction : str (可选)
        损失计算方式，可选 'mean'（平均值）, 'sum'（总和）, 'none'（不缩减）
        默认为 'mean'
        
    返回:
    float or torch.Tensor
        计算得到的MSE损失值
    """
    # 检查输入列是否存在
    if col1 not in df.columns or col2 not in df.columns:
        raise ValueError(f"列 '{col1}' 或 '{col2}' 不存在于DataFrame中")
    
    # 转换为PyTorch张量
    tensor1 = torch.tensor(df[col1].values, dtype=torch.float32)
    tensor2 = torch.tensor(df[col2].values, dtype=torch.float32)
    
    # 计算MSE损失
    mse_loss = nn.MSELoss(reduction=reduction)(tensor1, tensor2)
    
    # 如果不需要缩减，返回张量；否则返回标量值
    if reduction == 'none':
        return mse_loss
    else:
        return mse_loss.item()
    
def predict_h_on_raw_df_by_paiij_l(other_history_df,tishengji_df,a,b,coke_h,down_speed,bias,verbose=False):
    down_speed=(down_speed)*a*b
    coke_h=(coke_h)*a

    other_history_df=other_history_df.copy()
    tishengji_df=tishengji_df.copy()
    # 标准化时间戳
    other_history_df['timestamp']=pd.to_datetime(other_history_df['timestamp'])
    tishengji_df.timestamp=pd.to_datetime(tishengji_df.timestamp)

    # 添加coke_event
    tishengji_df['load_coke_1']=tishengji_df['load_coke_1'].map({'true':True,'false':False})
    df, event_col=detect_jump_up_events(tishengji_df)
    df=add_coke_event_count(df,event_col)

    # 计算装焦引起的料位上升
    df['up_h']=df['coke_event_count']*coke_h
    
    # 提升机重采样
    df=df.set_index('timestamp')
    tishengji_resample_df=df['up_h'].resample(rule='1min').median()
    
    # other_history重采样
    other_history_df=other_history_df.set_index('timestamp')
    other_history_df.liaowei=other_history_df.liaowei.astype(float)
    history_resample_df=other_history_df[['paij_l','liaowei']].resample('1min').median()
    
    # 计算排焦引起的料位下降
    result_df=pd.concat([history_resample_df,tishengji_resample_df],axis=1)
    result_df['paij_j_cumsum']=result_df['paij_l'].cumsum()-result_df['paij_l'].iloc[0]
    
    # 预测高度
    start_h=result_df['liaowei'].iloc[0]
    up_h=result_df['up_h']
    down_h=result_df['paij_j_cumsum']*down_speed

    result_df['predict_h']=start_h+up_h-down_h+bias
    result_df['loss']=calculate_mse_loss(result_df,col1='predict_h',col2='liaowei',reduction='none')
    if verbose:
    # 绘制结果
        result_df.liaowei.plot(legend=True,label='True')
        result_df.predict_h.plot(legend=True,label="predict")
        plt.legend()
    result_df['coke_h']=coke_h
    result_df['down_speed']=down_speed
    return result_df


def predict_h_on_coke_segment_df_by_paiij_l(df,a=1,b=1,coke_h=0.8,down_speed=0.00345,bias=0,verbose=False):
    df=df.copy()
    df=df.reset_index()
    df['mid_time']=pd.to_datetime(df['mid_time'])
    
    coke_h=coke_h*a
    down_speed=down_speed*a*b
    if verbose:
        print(f'coke_h:{coke_h}')
        print(f'down_speed:{down_speed}')
    
    df['up_h']=coke_h*df.index
    base = (df.paij_l_median * df.duration_hours * 60).cumsum()
    base -= base.iloc[0]  # 使初始值为0

    df['down_h'] = base * down_speed
    
    start_h=df.iloc[0]['liaowei_mean']
    
    df['predict_h']=start_h+df.up_h-df.down_h+bias
    
    df['e']=df['liaowei_mean']-df['predict_h']
    if verbose:
        df.plot(x='mid_time',y=['liaowei_mean','predict_h'])
        df.plot(x='mid_time',y=['e'])
    df['coke_h']=coke_h
    df['down_speed']=down_speed
    return df


def predict_h_on_raw_df_by_zhenfu(other_history_df,tishengji_df,a,b,coke_h,down_speed,bias,verbose=False):
    down_speed=(down_speed)*a*b
    coke_h=(coke_h)*a

    result_df['coke_h']=coke_h
    result_df['down_speed']=down_speed

    other_history_df=other_history_df.copy()
    tishengji_df=tishengji_df.copy()
    # 标准化时间戳
    other_history_df['timestamp']=pd.to_datetime(other_history_df['timestamp'])
    tishengji_df.timestamp=pd.to_datetime(tishengji_df.timestamp)

    # 添加coke_event
    tishengji_df['load_coke_1']=tishengji_df['load_coke_1'].map({'true':True,'false':False})
    df, event_col=detect_jump_up_events(tishengji_df)
    df=add_coke_event_count(df,event_col)

    # 计算装焦引起的料位上升
    df['up_h']=df['coke_event_count']*coke_h
    
    # 提升机重采样
    df=df.set_index('timestamp')
    tishengji_resample_df=df['up_h'].resample(rule='1min').median()
    
    # other_history重采样
    other_history_df=other_history_df.set_index('timestamp')
    other_history_df.liaowei=other_history_df.liaowei.astype(float)
    history_resample_df=other_history_df[['paij_l','liaowei']].resample('1min').median()
    
    # 计算排焦引起的料位下降
    result_df=pd.concat([history_resample_df,tishengji_resample_df],axis=1)
    result_df['zhenfu_cumsum']=result_df['zhenfu_mean'].cumsum()-result_df['zhenfu'].iloc[0]
    
    # 预测高度
    start_h=result_df['liaowei'].iloc[0]
    up_h=result_df['up_h']
    down_h=result_df['zhenfu_cumsum']*down_speed

    result_df['predict_h']=start_h+up_h-down_h+bias
    result_df['loss']=calculate_mse_loss(result_df,col1='predict_h',col2='liaowei',reduction='none')
    if verbose:
    # 绘制结果
        result_df.liaowei.plot(legend=True,label='True')
        result_df.predict_h.plot(legend=True,label="predict")
        plt.legend()
    
    return result_df

def predict_h_on_coke_segment_df_by_zhenfu(df,a=1,b=1,coke_h=0.8,down_speed=0.00345,bias=0,verbose=False):
    df=df.copy()
    df=df.reset_index()


    df['mid_time']=pd.to_datetime(df['mid_time'])
    
    coke_h=coke_h*a
    down_speed=down_speed*a*b

    df['coke_h']=coke_h
    df['down_speed']=down_speed

    if verbose:
        print(f'coke_h:{coke_h}')
        print(f'down_speed:{down_speed}')
    
    df['up_h']=coke_h*df.index
    base = (df['zhenfu_mean'] * df.duration_hours * 60).cumsum()
    base -= base.iloc[0]  # 使初始值为0

    df['down_h'] = base * down_speed
    
    start_h=df.iloc[0]['liaowei_mean']
    
    df['predict_h']=start_h+df.up_h-df.down_h+bias
    
    df['e']=df['liaowei_mean']-df['predict_h']
    if verbose:
        print(df['start_time'].iloc[0])
        print(df['start_time'].iloc[-1])

        df.plot(x='mid_time',y=['liaowei_mean','predict_h'])
        df.plot(x='mid_time',y=['e'])
    
    return df
