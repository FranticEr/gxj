import sqlalchemy

def generate_column_mapping(cls):
    mapping = {}
    # 遍历类的所有属性
    for attr_name, attr_value in cls.__dict__.items():
        if isinstance(attr_value, sqlalchemy.orm.attributes.InstrumentedAttribute):
            # 获取数据库列名
            db_column_name = attr_value.name  # 使用 key 而不是 name
            # 映射：数据库列名 -> Python 属性名
            mapping[db_column_name] = attr_name
    return mapping

def with_column_mapping(cls):
    """类装饰器，为类添加 column_mapping 属性"""
    cls._column_mapping = generate_column_mapping(cls)
    cls._re_colum_mapping={
        y:x for x,y in cls.column_mapping.items()
    }
    return cls

from sqlalchemy.ext.hybrid import hybrid_property
def get_labeled_columns(model_class):
    """
    通用的方法，返回带有属性名标签的列列表
    适用于任何 SQLAlchemy 模型类
    """
    columns = []
    
    # 处理数据库列字段
    for attr_name in model_class.__mapper__.attrs.keys():
        if hasattr(model_class, attr_name) and not attr_name.startswith('_'):
            column = getattr(model_class, attr_name)
            columns.append(column.label(attr_name))
    
    # 处理混合属性
    for attr_name, attr_value in model_class.__dict__.items():
        if isinstance(attr_value, hybrid_property) and not attr_name.startswith('_'):
            hybrid_column = getattr(model_class, attr_name)
            columns.append(hybrid_column.label(attr_name))
    
    return columns
# 使用示例：

# # 在你的模型类中
# class GxjAdd(Base):
#     # ... 其他代码保持不变 ...
    
#     @classmethod
#     def query_columns(cls):
#         return get_labeled_columns(cls)

# # 使用方式保持不变
# query = con.session.query(*GxjAdd.query_columns()).limit(100)

# # 也可以直接使用函数
# query = con.session.query(*get_labeled_columns(GxjAdd)).limit(100)



from sqlalchemy.ext.hybrid import hybrid_property
class LabeledColumnsMixin:
    """
    混合类，为 SQLAlchemy 模型提供 query_columns 方法
    """
    
    @classmethod
    def query_columns(cls):
        """
        返回带有属性名标签的列列表
        """
        columns = []
        
        # 处理数据库列字段
        for attr_name in cls.__mapper__.attrs.keys():
            if hasattr(cls, attr_name) and not attr_name.startswith('_'):
                column = getattr(cls, attr_name)
                columns.append(column.label(attr_name))
        
        # 处理混合属性
        for attr_name, attr_value in cls.__dict__.items():
            if isinstance(attr_value, hybrid_property) and not attr_name.startswith('_'):
                hybrid_column = getattr(cls, attr_name)
                columns.append(hybrid_column.label(attr_name))
        
        return columns
# # 在你的模型类中使用混合类
# class GxjAdd(LabeledColumnsMixin, Base):
#     # ... 其他代码保持不变 ...
    
#     # 不再需要定义 query_columns 方法，因为它已经从混合类继承了

# # 使用方式保持不变
# query = con.session.query(*GxjAdd.query_columns()).limit(100)