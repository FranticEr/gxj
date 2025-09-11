import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 正确的连接字符串格式
def create_mysql_engine(host, port, user, password, database):
    # 确保密码中的特殊字符已转义
    from urllib.parse import quote_plus
    safe_password = quote_plus(password)
    
    connection_string = (
        f"mysql+pymysql://{user}:{safe_password}@{host}:{port}/{database}"
        "?charset=utf8mb4"
    )
    return create_engine(
        connection_string,
        pool_size=5,
        max_overflow=10,
        pool_timeout=30,
        pool_recycle=3600,
        connect_args={
            'connect_timeout': 10
        }
    )
# 使用示例
# try:
#     engine = create_mysql_engine(
#         host='127.0.0.1',  # 确保是IP地址或可解析的主机名
#         port=3306,            # 默认MySQL端口
#         user='root',
#         password='77885566',  # 包含特殊字符的密码
#         database='app'
#     )
    
#     # 测试连接
#     with engine.connect() as conn:
#         print("连接成功!")
        
#     # 使用Pandas读取数据
#     df = pd.read_sql("SELECT 1", engine)
#     print(df)
    
# except Exception as e:
#     print(f"连接失败: {e}")
import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote_plus
import logging
from typing import Optional
def create_mysql_engine_with_test(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    test: bool = True
) -> Optional[create_engine]:
    """
    创建并测试MySQL数据库引擎连接
    
    参数:
        host: 数据库主机地址
        port: 数据库端口
        user: 数据库用户名
        password: 数据库密码
        database: 数据库名称
        readonly: 是否设置为只读模式 (默认为True)
        test: 是否执行连接测试 (默认为True)
        
    返回:
        SQLAlchemy引擎实例(如果连接成功)，连接失败时返回None
    """
    try:
        # 安全处理密码中的特殊字符
        safe_password = quote_plus(password)
        
        # 构建连接字符串
        conn_str = (
            f"mysql+pymysql://{user}:{safe_password}@{host}:{port}/{database}"
            "?charset=utf8mb4&ssl_disabled=True"
        )
        
        # 创建带连接池的引擎
        engine = create_engine(
                conn_str,
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=3600,
                connect_args={
                    'connect_timeout': 10
                }
            )
        # 如果设置测试连接，执行连接测试
        if test:
            try:
                # 使用轻量级测试查询
                with engine.connect() as conn:
                    print("连接成功!")
                    # 使用Pandas读取数据
                    df = pd.read_sql("SELECT 1",conn)
                    print(df)
                logging.info(f"✅ 数据库连接成功！测试值: {str(df)}")
                
                # 可选：记录数据库元数据信息
                logging.info(f"数据库类型: {engine.dialect.name}")
                logging.info(f"数据库版本: {engine.dialect.server_version_info}")
                
            except Exception as e:
                logging.error(f"❌ 连接测试失败: {e}")
                # 安全关闭无效引擎
                engine.dispose()
                return None
        
        return engine,conn_str
    
    except Exception as e:
        logging.error(f"❌ 引擎创建失败: {e}")
        return None,None
    
class MySQLConnector:
    def __init__(self,host, port, user, password, database):
        self.host=host
        self.port=port
        self.database=database
        self.engine=self.init_mysql_conn(host, port, user, password, database)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()
        pass
    def init_mysql_conn(self,host, port, user, password, database):
        self.engine,self.con_string=create_mysql_engine_with_test(host, port, user, password, database,test=True)
        return self.engine
    def get_new_session(self):
        self.session=self.Session()
        return self.session
    def get_engine(self):
        return self.engine