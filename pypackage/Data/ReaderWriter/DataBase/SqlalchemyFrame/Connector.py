from sqlalchemy.orm import Session
from sqlalchemy import engine
class Connector:
    def init_conn(self,host, port, user, password, database):
        pass
    def get_new_session(self)->Session:
        pass
    def get_engine(self)->engine:
        pass