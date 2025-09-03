from datetime import datetime,timedelta
import pandas as pd
import torch

class Reader:
    def get_sample(self,start_time,end_time)->torch.Tensor:
        pass
    pass

class Writer:
    def write_predict(self,predict_df:pd.DataFrame):
        pass
    pass

class Model:
    def predict(self,sample):
        pass
    def set_predict_interval_time(self,predict_interval_time):
        pass
    def make_timestamp(self,last_time:datetime,predict,verbose=False):
        pass
    def get_model_name(self):
        return self.model_name
    
class Task():
    def get_task_time(self):
        pass
    def get_predict_time(self):
        pass
    def make_info(self):
        pass
    def set_task_name(self,name:str):
        pass
    def get_task_name(self):
        pass
    def run(self):
        pass