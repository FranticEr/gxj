from torch.utils.data import Dataset
import pandas as pd
from datetime import timedelta
def get_zone_list(df:pd.DataFrame, window_size=10, hop_size=5):
        """
        Splits the DataFrame into zones based on the window and hop sizes.

        Args:
            df (pd.DataFrame): The DataFrame to be split into zones.

        Returns:
            list: A list of DataFrames, each representing a zone.
        """
        zones = []
        for start in range(0, len(df) - window_size + 1, hop_size):
            end = start + window_size
            zones.append([ start,end])
        # zones.pop()
        return zones
def get_time_zone_list(df,time_column='timestamp',window_size:timedelta=pd.Timedelta(hours=3),hop_size:timedelta=pd.Timedelta(minutes=10),verbose=False):

    # 获取起始时间和结束时间（起始时间截断到分钟精度）
    start_time = df[time_column].min().floor('min')
    max_timestamp = df[time_column].max()

    zones = []
    current_start = start_time

    # 循环直到窗口结束时间超过最大时间戳
    while current_start + window_size <= max_timestamp:
        current_end = current_start + window_size
        zones.append([current_start, current_end])
        
        # 移动窗口起始点
        current_start += hop_size
    if verbose:
        print(f"共生成 {len(zones)} 个时间窗口")
    return zones

class LineDFDataset(Dataset):
    def __init__(self, data:pd.DataFrame):
        """
        Initializes the DFDataset with the provided data.

        Args:
            data (list): A list of data items to be used in the dataset.
        """
        self.data = data

    def __len__(self):
        """
        Returns the number of items in the dataset.

        Returns:
            int: The number of items in the dataset.
        """
        return len(self.data)

    def __getitem__(self, idx):
        """
        Retrieves an item from the dataset at the specified index.

        Args:
            idx (int): The index of the item to retrieve.

        Returns:
            The data item at the specified index.
        """
        return self.data[idx]
    
class ZoneDFDataset(Dataset):
    def __init__(self, data:pd.DataFrame,window_size=10,hop_size=5,with_idx=False,*args,**kwargs):
        """
        Initializes the DFDataset with the provided data.

        Args:
            data (list): A list of data items to be used in the dataset.
        """
        self.data = data

        self.window_size = window_size
        self.hop_size = hop_size
        self.zones = self.get_zones()
        self.with_idx=with_idx
    def get_zones(self):
        """
        Splits the DataFrame into zones based on the window and hop sizes.

        Returns:
            list: A list of DataFrames, each representing a zone.
        """
        return get_zone_list(self.data, self.window_size, self.hop_size)
        
    def __len__(self):
        """
        Returns the number of items in the dataset.

        Returns:
            int: The number of items in the dataset.
        """
        return len(self.zones)

    def __getitem__(self, idx):
        """
        Retrieves an item from the dataset at the specified index.

        Args:
            idx (int): The index of the item to retrieve.

        Returns:
            The data item at the specified index.
        特性：
            数据表中含有index信息，标记了读取的数据在整个表中的位置，可以通过这个信息在可视化中绘制整个表格
        """
        sample=self.data.iloc[self.zones[idx][0]:self.zones[idx][1]]
        if self.with_idx:
            return sample , {"index":idx,"zones":self.zones[idx]}
        return sample

class TimeZoneDFDataset(Dataset):
    def __init__(self,data:pd.DataFrame,
                 window_size:timedelta,
                 hop_size:timedelta,with_idx:bool,
                 time_column='timestamp',
                 verbose=False,
                 *args,**kwargs):
        self.data=data
        self.time_column=time_column
        self.window_size=window_size
        self.hop_size=hop_size
        self.with_idx=with_idx
        self.zones=get_time_zone_list(self.data,
                                      window_size=window_size,
                                      hop_size=hop_size,
                                      verbose=verbose)
    def __len__(self):
        return len(self.zones)
    def __getitem__(self, index):
        start_time,end_time=self.zones[index]
        sample=self.data[self.data['timestamp'].between(start_time,end_time)]
        if self.with_idx:
            return sample , {"index":index,"zones":[start_time.value,end_time.value]}
        return sample

from typing import Literal, Type, Callable, Any,Optional
from torch.utils.data import Dataset
import pandas as pd

class GenericDatasetFactory:
    """通用数据集工厂，支持索引和时间窗口两种模式"""
    
    def __init__(
        self, 
        dataset_class: Type[Dataset],
        window_size: Any,
        hop_size: Any,
        with_idx: Optional[bool] = None,  # 显式支持 with_idx 参数
        mode: Literal['train', 'val', 'test'] = 'train',
        *args,
        **kwargs
    ):
        """
        初始化通用数据集工厂
        
        Args:
            dataset_class: 要创建的数据集类 (ZoneDFDataset/TimeZoneDFDataset)
            window_size: 窗口大小（整数或时间间隔）
            hop_size: 滑动步长（整数或时间间隔）
            with_idx: 是否返回索引信息（显式优先级最高）
            mode: 运行模式，决定是否返回索引信息（当 with_idx 为 None 时生效）
        """
        self.dataset_class = dataset_class
        self.window_size = window_size
        self.hop_size = hop_size
        self.mode = mode
        
        # 显式 with_idx 参数优先级最高
        if with_idx is not None:
            self.with_idx = with_idx
        else:
            # 根据模式设置是否返回索引
            self.with_idx = (mode != 'train')
        
        # 存储额外参数
        self.kwargs = kwargs
    
    def __call__(self, df: pd.DataFrame, *args, **kwds) -> Dataset:
        """创建数据集实例"""
        return self.dataset_class(
            data=df,
            window_size=self.window_size,
            hop_size=self.hop_size,
            with_idx=self.with_idx,
            **self.kwargs
        )


# 索引窗口工厂（兼容原有ZoneDFDatasetFactory）
class ZoneDFDatasetFactory(GenericDatasetFactory):
    def __init__(
        self, 
        window_size, 
        hop_size, 
        with_idx=None,  # 显式添加 with_idx 参数
        *args, 
        **kwargs
    ):
        super().__init__(
            dataset_class=ZoneDFDataset,
            window_size=window_size,
            hop_size=hop_size,
            with_idx=with_idx,  # 传递 with_idx
            *args,
            **kwargs
        )
# 带模式的索引窗口工厂
class ModeZoneDFDatasetFactory(GenericDatasetFactory):
    def __init__(
        self, 
        window_size, 
        hop_size, 
        mode, 
        with_idx=None,  # 显式添加 with_idx 参数（可选覆盖）
        *args, 
        **kwargs
    ):
        super().__init__(
            dataset_class=ZoneDFDataset,
            window_size=window_size,
            hop_size=hop_size,
            with_idx=with_idx,  # 传递 with_idx
            mode=mode,
            *args,
            **kwargs
        )
# 时间窗口工厂（兼容原有TimeZoneDFDatasetFactory）
class TimeZoneDFDatasetFactory(GenericDatasetFactory):
    def __init__(
        self, 
        window_size:timedelta, 
        time_column:str,
        hop_size:timedelta, 
        with_idx=None,  # 显式添加 with_idx 参数
        *args, 
        **kwargs
    ):
        super().__init__(
            dataset_class=TimeZoneDFDataset,
            time_column=time_column,
            window_size=window_size,
            hop_size=hop_size,
            with_idx=with_idx,  # 传递 with_idx
            *args,
            **kwargs
        )
# 带模式的时间窗口工厂
class ModeTimeZoneDFDatasetFactory(GenericDatasetFactory):
    def __init__(
        self, 
        window_size:timedelta, 
        time_column:str,
        hop_size:timedelta, 
        mode:Literal['train','val','test'], 
        with_idx=None,  # 显式添加 with_idx 参数（可选覆盖）
        *args, 
        **kwargs
    ):
        super().__init__(
            dataset_class=TimeZoneDFDataset,
            time_column=time_column,
            window_size=window_size,
            hop_size=hop_size,
            with_idx=with_idx,  # 传递 with_idx
            mode=mode,
            *args,
            **kwargs
        )