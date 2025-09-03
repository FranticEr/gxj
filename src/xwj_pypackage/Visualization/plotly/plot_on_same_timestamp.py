import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

def plot_multiple_tables(data_configs, title="Multi-Table Visualization", 
                         xaxis_title="Time", yaxis_titles=None, 
                         height=600, width=1000):
    """
    将多个数据表的不同变量绘制在同一张图中
    
    参数:
    data_configs : list of dicts
        每个字典包含:
        - 'df': pandas.DataFrame (包含时间戳列)
        - 'time_col': str (时间戳列名)
        - 'variables': list of dicts (要绘制的变量配置)
            每个变量配置包含:
            - 'name': str (变量在df中的列名)
            - 'display_name': str (图例中显示的名称)
            - 'color': str (可选，十六进制颜色码)
            - 'dash': str (可选，线型，如'dash', 'dot')
            - 'width': int (可选，线宽)
            - 'yaxis': str (可选，指定右侧y轴，如'y2')
    
    title : str, 图表标题
    xaxis_title : str, x轴标题
    yaxis_titles : list, 各y轴标题 [左侧y轴标题, 右侧y轴标题]
    height : int, 图表高度
    width : int, 图表宽度
    
    返回:
    plotly.graph_objects.Figure
    """
    # 1. 检查是否需要右侧y轴
    need_secondary_y = any(
        any(var.get('yaxis') == 'y2' for var in config['variables'])
        for config in data_configs
    )
    
    # 2. 创建图表框架
    fig = make_subplots(specs=[[{"secondary_y": need_secondary_y}]])
    
    # 3. 设置布局
    fig.update_layout(
        title=title,
        height=height,
        width=width,
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    # 4. 添加所有数据轨迹
    for config in data_configs:
        df = config['df']
        time_col = config['time_col']
        
        # 确保时间列是datetime类型
        if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
            df[time_col] = pd.to_datetime(df[time_col])
        
        for var in config['variables']:
            # 设置轨迹参数
            trace_params = {
                'x': df[time_col],
                'y': df[var['name']],
                'name': var.get('display_name', var['name']),
                'mode': 'lines',
                'line': {
                    'color': var.get('color', None),
                    'dash': var.get('dash', 'solid'),
                    'width': var.get('width', 2)
                }
            }
            
            # 检查是否使用右侧y轴
            secondary_y = var.get('yaxis') == 'y2'
            
            # 添加轨迹
            fig.add_trace(
                go.Scatter(**trace_params),
                secondary_y=secondary_y
            )
    
    # 5. 设置坐标轴标签
    fig.update_xaxes(title_text=xaxis_title)
    
    if yaxis_titles:
        if need_secondary_y:
            fig.update_yaxes(title_text=yaxis_titles[0], secondary_y=False)
            fig.update_yaxes(title_text=yaxis_titles[1], secondary_y=True)
        else:
            fig.update_yaxes(title_text=yaxis_titles[0])
    
    return fig
# # 示例数据准备
# import numpy as np
# import pandas as pd

# # 创建3个示例数据表
# df1 = pd.DataFrame({
#     'timestamp': pd.date_range('2023-01-01', periods=100, freq='h'),
#     'temperature': np.random.normal(25, 5, 100),
#     'pressure': np.random.normal(100, 10, 100)
# })

# df2 = pd.DataFrame({
#     'time': pd.date_range('2023-01-01', periods=80, freq='90min'),
#     'flow_rate': np.random.uniform(10, 50, 80),
#     'valve_position': np.random.choice([0, 25, 50, 75, 100], 80)
# })

# df3 = pd.DataFrame({
#     'event_time': pd.date_range('2023-01-01 06:00', periods=50, freq='2h'),
#     'energy_consumption': np.random.normal(500, 100, 50)
# })

# # 配置要绘制的变量
# data_configs = [
#     {
#         'df': df1,
#         'time_col': 'timestamp',
#         'variables': [
#             {'name': 'temperature', 'display_name': '温度 (°C)', 'color': '#FF5733'},
#             {'name': 'pressure', 'display_name': '压力 (kPa)', 'color': '#33A2FF', 'dash': 'dot'}
#         ]
#     },
#     {
#         'df': df2,
#         'time_col': 'time',
#         'variables': [
#             {'name': 'flow_rate', 'display_name': '流量 (L/min)', 'color': '#33FF57'},
#             {'name': 'valve_position', 'display_name': '阀门开度 (%)', 'color': '#A833FF', 'dash': 'dashdot'}
#         ]
#     },
#     {
#         'df': df3,
#         'time_col': 'event_time',
#         'variables': [
#             {'name': 'energy_consumption', 'display_name': '能耗 (kWh)', 
#              'color': '#FF33F3', 'width': 3, 'yaxis': 'y2'}
#         ]
#     }
# ]

# # 创建图表
# fig = plot_multiple_tables(
#     data_configs,
#     title="生产过程多参数监控",
#     xaxis_title="时间",
#     yaxis_titles=["主要参数", "能耗 (kWh)"],
#     height=700
# )

# # 显示图表
# fig.show()