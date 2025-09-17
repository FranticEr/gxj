import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams['font.sans-serif'] = ['SimHei']  # 使用黑体
plt.rcParams['axes.unicode_minus'] = False    # 解决负号显示问题
def visualize_loss_fit(loss, slope, intercept):
    """
    可视化损失散点图及其线性拟合曲线
    
    参数:
        loss (array-like): 损失值序列
        slope (float): 线性拟合的斜率
        intercept (float): 线性拟合的截距
        
    返回:
        None (直接显示图表)
    """
    # 确保输入为NumPy数组
    loss = np.asarray(loss)
    
    # 创建x轴索引
    x = np.arange(len(loss))
    
    # 创建图表
    plt.figure(figsize=(10, 6))
    
    # 绘制损失散点图
    plt.scatter(x, loss, color='blue', alpha=0.7, label='预测误差')
    
    # 绘制拟合曲线
    plt.plot(x, slope * x + intercept, 'r-', linewidth=2, label='线性拟合')
    
    # 添加零参考线
    plt.axhline(y=0, color='k', linestyle='--', alpha=0.5)
    
    # 添加标签和图例
    plt.title('预测误差分析')
    plt.xlabel('时间点')
    plt.ylabel('预测误差')
    plt.legend()
    
    # 添加网格线
    plt.grid(True, linestyle='--', alpha=0.3)
    
    # 显示图表
    plt.tight_layout()
    plt.show()
def fit_loss(loss,verbos=False):
    x = np.arange(len(loss))
    slope, intercept = np.polyfit(x, loss, 1)
    if verbos:
        visualize_loss_fit(loss,slope,intercept)
    return slope,intercept

def calcualte_and_fit_loss(predict,ture,verbose):
    loss=predict-ture
    slope,intercept=fit_loss(loss,verbos=verbose)
    return loss,slope,intercept