import pandas as pd
import inspect
import numpy as np
import logging
from sqlalchemy import Column
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import RelationshipProperty

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_column_comments(model_class, include_calculated=True):
    """获取唯一的列注释作为列名"""
    column_comments = {}
    comment_counts = {}
    
    # 处理数据库列
    for column in model_class.__table__.columns:
        # 获取注释，如果没有则使用属性名
        comment = column.comment
        if not comment:
            comment = column.key
        
        # 处理重复的comment
        if comment in comment_counts:
            comment_counts[comment] += 1
            unique_comment = f"{comment}_{comment_counts[comment]}"
        else:
            comment_counts[comment] = 1
            unique_comment = comment
        
        column_comments[column.key] = unique_comment
    
    # 处理计算属性 - 使用更安全的方式避免触发混合属性
    if include_calculated:
        # 遍历类的__dict__而不是使用inspect.getmembers()
        for name, value in model_class.__dict__.items():
            # 只处理property对象
            if isinstance(value, property) and not name.startswith('_'):
                # 尝试从文档字符串获取注释
                doc = value.__doc__ or ""
                comment = doc.strip().split('\n')[0] if doc else name
                
                # 处理重复的comment
                if comment in comment_counts:
                    comment_counts[comment] += 1
                    unique_comment = f"{comment}_{comment_counts[comment]}"
                else:
                    comment_counts[comment] = 1
                    unique_comment = comment
                
                column_comments[name] = unique_comment
    
    return column_comments

def results_to_dataframe_with_comments(results, model_class=None):
    """
    将结果集转换为DataFrame（使用comment作为列名）
    
    参数:
        results: SQLAlchemy 结果集
        model_class: (可选)模型类
        
    返回:
        Pandas DataFrame
    """
    if not results:
        logger.info("空结果集，返回空DataFrame")
        return pd.DataFrame()
    
    # 自动检测模型类
    if model_class is None:
        try:
            model_class = results[0].__class__
            logger.debug(f"自动检测到模型类: {model_class.__name__}")
        except Exception as e:
            logger.error(f"无法自动检测模型类: {str(e)}")
            return pd.DataFrame()
    
    # 获取属性名到comment的映射
    try:
        comment_mapping = get_column_comments(model_class)
        logger.debug(f"获取到 {len(comment_mapping)} 个列注释")
    except Exception as e:
        logger.error(f"获取列注释失败: {str(e)}")
        return pd.DataFrame()
    
    # 构建数据字典 - 只在实例级别访问属性
    data_list = []
    for record in results:
        item = {}
        for prop_name, comment_name in comment_mapping.items():
            try:
                # 只在实例级别访问属性
                value = getattr(record, prop_name, None)
                
                # 特殊处理时间类型
                if prop_name == 'timestamp' and isinstance(value, str):
                    try:
                        value = pd.to_datetime(value)
                    except:
                        pass
                
                item[comment_name] = value
            except Exception as e:
                logger.warning(f"获取属性 {prop_name} 失败: {str(e)}")
                item[comment_name] = None
        data_list.append(item)
    
    # 创建DataFrame
    try:
        df = pd.DataFrame(data_list)
        logger.info(f"成功创建DataFrame，包含 {len(df)} 行和 {len(df.columns)} 列")
        return df
    except Exception as e:
        logger.error(f"创建DataFrame失败: {str(e)}")
        return pd.DataFrame()

# # 使用示例
# if __name__ == "__main__":
#     # from your_module import conn, GxjOtherHistory
    
#     # 查询数据
#     last = conn.session.query(GxjOtherHistory).order_by(GxjOtherHistory.id.desc()).limit(5)
#     results = last.all()
    
#     # 转换为DataFrame
#     df = results_to_dataframe_with_comments(results)
    
#     if not df.empty:
#         print("DataFrame 列名:", df.columns.tolist())
#         print("\n前两行数据:")
#         display(df.head(2))
def get_df_from_db_by_timezone(
        session, 
        sqlalchemy_model, 
        start_time, 
        end_time,
        time_column='timestamp'  # 新增参数：指定时间列名
    ):
    # 动态获取时间列
    time_col = getattr(sqlalchemy_model, time_column)
    # 构建带列名过滤的查询
    query = session.query(sqlalchemy_model).filter(time_col.between(start_time, end_time))
    df = pd.read_sql_query(query.statement, session.bind)
    return df
def get_df_all(
        session, 
        sqlalchemy_model,):
    query=session.query(sqlalchemy_model)
    df=pd.read_sql_query(query.statement,session.bind)
    return df