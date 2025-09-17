import numpy as np
import numpy as np

def predict_delta_h_on_coke_segment_by_zhenfu(coke_h, down_speed, zhenfu, duration_hours, verbose=False):
    """
    基于振幅和时长序列预测焦炭料位变化
    
    参数:
        coke_h (float): 初始焦高
        down_speed (float): 焦炭下降速度
        zhenfu (pd.Series/array): 振幅序列
        duration_hours (pd.Series/array): 时长序列(小时)
        verbose (bool): 是否打印详细信息
        
    返回:
        np.array: 料位变化预测值序列
        
    算法说明:
        1. 使用梯形法则计算累积下降高度
        2. 上升高度 = 初始焦高 × 时间点索引
        3. 料位变化 = 上升高度 - 下降高度
    """
    # 确保输入为NumPy数组（避免pandas索引问题）
    zhenfu = np.asarray(zhenfu)
    duration_hours = np.asarray(duration_hours)
    
    n = len(zhenfu)
    if n < 2:
        raise ValueError("需要至少2个数据点进行计算")
    
    # 预计算乘积减少重复计算
    products = duration_hours * zhenfu*60
    
    # 初始化下降高度数组
    down_h = np.zeros(n)
    
    # 特殊处理前两个点
    down_h[1] = down_speed * (0.5 * products[0] + 0.5 * products[1])
    
    # 计算后续点的下降高度
    for i in range(2, n):
        # 使用预计算值提高效率
        down_h[i] = down_speed * (0.5 * products[0] + 
                                  np.sum(products[1:i]) + 
                                  0.5 * products[i])
    
    # 计算上升高度（线性增长）
    up_h = coke_h * np.arange(n)
    
    # 计算料位变化
    delta_h = up_h - down_h
    
    if verbose:
        print(f"计算详情 (n={n}):")
        print(f"上升高度: {up_h.tolist()}")
        print(f"下降高度: {down_h.tolist()}")
        print(f"料位变化: {delta_h.tolist()}")
    
    return delta_h

def predict_delta_h_on_raw_by_zhenfu(coke_h,down_speed,coke_num,zhenfu,verbose):
    """
    基于原始振幅序列预测料位变化（简化模型）
    
    参数:
        coke_h (float): 单次装焦料位上升高度
        down_speed (float): 焦炭下降速度
        coke_num (pd.Series/array): 焦炭装载次数序列
        zhenfu (pd.Series/array): 振幅序列
        verbose (bool): 是否打印详细信息
        
    返回:
        tuple: (delta_h)
            - delta_h: 料位变化预测值

            
    算法说明:
        1. 上升高度 = 单次装焦高度 × (当前装载次数 - 初始装载次数)
        2. 下降高度 = 下降速度 × 振幅累积和（首项振幅设为0）
        3. 料位变化 = 上升高度 - 下降高度
    """
    coke_num=coke_num-coke_num[0]
    up_h=coke_h*coke_num
    zhenfu[0]=0
    down_h=down_speed*zhenfu.cumsum()
    delta_h=up_h-down_h
    if verbose:
        print(f"上升高度: {up_h.tolist()}")
        print(f"下降高度: {down_h.tolist()}")
        print(f"料位变化: {delta_h.tolist()}")
    return delta_h

def predict_delta_h_on_coke_segment_by_paij(coke_h,down_speed,duration_hours,verbose):
    pass

def predict_delta_h_on_raw_by_paij(coke_h,down_speed,coke_num,verbose):
    pass