import numpy as np
import pandas as pd
import torch
from torch.nn import Module
from datetime import datetime,timedelta
from typing import Literal
def recent_feature(df,time_column='timestamp',minutes_list=[10,30,60,120],with_now=True):
    feature_list=[]
    if with_now:
        feature_now=df[df[time_column]==df[time_column].max()].drop(columns=[time_column]).values.squeeze()
        feature_list.append(feature_now)
        # print(feature_now.shape)
    for i in minutes_list:
        feature_list.append(df[df[time_column].between(df[time_column].max()-pd.Timedelta(minutes=i),df[time_column].max())].mean().drop(labels=time_column).values)
    
    feature=np.stack(feature_list,axis=1).astype(float)
    feature=torch.tensor(feature).to(torch.float32)
    
    return feature
from torch.nn import Module
class RecentFeature(Module):
    def __init__(self,time_column='timestamp',minutes_list=[10,30,60,120],with_now=True, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.time_column=time_column
        self.minutes_list=minutes_list
        self.with_now=with_now
    def forward(self,df):
        self.columns=df.columns.to_list()
        return recent_feature(df,self.time_column,self.minutes_list,with_now=self.with_now)
    def build_label_list(self):
        self.label_list=[]
        if self.with_now:
            self.label_list.append('now')
        for item  in self.minutes_list:
            self.label_list.append(str(item))
        return self.label_list
    def get_info(self,mode:Literal['list','dict']='list'):
        return self.build_label_list()

    
def prompt_feature(df,time_column='timestamp',label_range=12,minutes_list=[12,24,36,48,60]):
    feature_list=[]
    df=df.copy()
    df[time_column]=pd.to_datetime(df[time_column])
    oldest_time=df[time_column].min()
    for i in minutes_list:
        feature_list.append(df[df[time_column].between(oldest_time,oldest_time+pd.Timedelta(minutes=i))].mean().drop(labels=time_column).values)
    feature=np.stack(feature_list,axis=1).astype(float)
    feature=torch.tensor(feature).to(torch.float32)
    start_time=df[time_column].min()
    end_time=df[time_column].min()+pd.Timedelta(minutes=minutes_list[-1])-pd.Timedelta(minutes=label_range)
    label=df[df[time_column].between(start_time,end_time)].mean().drop(labels=time_column).values
    label=torch.tensor(label.astype(float)).to(torch.float32)
    return feature,label
from typing import LiteralString,Literal
class PromptFeature(Module):
    def __init__(self,time_column='timestamp',label_range=12,minutes_list=[12,24,36,48,60], out_mode:Literal["list",'dict']='list',*args, **kwargs):
        super().__init__(*args, **kwargs)
        self.time_column=time_column
        self.label_range=label_range
        self.minutes_list=minutes_list
        self.out_mode=out_mode
    def forward(self,df):
        feature,label=prompt_feature(df,time_column=self.time_column,label_range=self.label_range,minutes_list=self.minutes_list)
        if self.out_mode=='list':
            return feature,label
        elif self.out_mode=='dict':
            return {'feature':feature,'label':label}
        

def recent_avg_prompt_feature(df,label_column=['paij_t'],promp_column=['paij_l'],time_column='timestamp',label_range=12,minutes_list=[12,24,36,48,60]):
    feature_list=[]
    oldest_time=df[time_column].min()
    for i in minutes_list:
        feature_list.append(df[df[time_column].between(oldest_time,oldest_time+pd.Timedelta(minutes=i))].mean().drop(labels=time_column)[promp_column].values)
    feature=np.stack(feature_list,axis=1).astype(float)
    feature=torch.tensor(feature).to(torch.float32)

    start_time=df[time_column].max()-pd.Timedelta(minutes=label_range)
    end_time=df[time_column].max()

    label=df[df[time_column].between(start_time,end_time)].mean().drop(labels=time_column)[label_column].values
    label=torch.tensor(label.astype(float)).to(torch.float32)
    return feature,label

from typing import LiteralString,Literal
class RecentAVGPromptFeature(Module):
    def __init__(self,label_column:list=['paij_t'],promp_column:list=['paij_l'],time_column:str='timestamp',label_range=12,minutes_list:list=[12,24,36,48,60], out_mode:Literal["list",'dict']='list',*args, **kwargs):
        super().__init__(*args, **kwargs)
        self.time_column=time_column
        self.label_range=label_range
        self.minutes_list=minutes_list
        self.out_mode=out_mode
        self.label_column=label_column
        self.prompt_column=promp_column
    def forward(self,df):
        feature,label=recent_avg_prompt_feature(df,label_column=self.label_column,promp_column=self.prompt_column,time_column=self.time_column,label_range=self.label_range,minutes_list=self.minutes_list)
        if self.out_mode=='list':
            return feature,label
        elif self.out_mode=='dict':
            return {'feature':feature,'label':label}
    def build_label_list(self):
        self.label_list=[str(item) for item in self.minutes_list ]
        return self.label_list
    def get_info(self,mode:Literal['list','dict']='list'):
        return self.build_label_list()
