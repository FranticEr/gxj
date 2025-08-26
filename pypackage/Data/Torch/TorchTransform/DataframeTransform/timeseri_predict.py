from torch.nn import Module
import pandas as pd
class Column_DirectPredictTransform(Module):
    def __init__(self,x_columns,y_columns):
        """
        A transformation that directly predicts the output without any transformation.
        
        Args:
            x_columns (list): List of input feature column names.
            y_columns (list): List of output target column names.
        """
        super(Column_DirectPredictTransform, self).__init__()
        self.x_columns = x_columns
        self.y_columns = y_columns
    def forward(self, df:pd.DataFrame):
        """
        Directly predict the output without any transformation.
        """
        df = df.copy()
        x = df[self.x_columns].values
        y = df[self.y_columns].values
        x = x.astype('float32')
        y = y.astype('float32')
        return x, y
    
class Future_DirectPredictTransform(Module):
    def __init__(self,x_columns,y_columns,history_length=720):
        """
        A transformation that directly predicts the output without any transformation.
        
        Args:
            x_columns (list): List of input feature column names.
            y_columns (list): List of output target column names.
        """
        super().__init__()
        self.x_columns = x_columns
        self.y_columns = y_columns
        self.history_length = history_length

    def forward(self, df:pd.DataFrame):
        """
        Directly predict the output without any transformation.
        """
        df = df.copy()
        x = df[self.x_columns+self.y_columns].values
        x = x[:self.history_length]
        
        y = df[self.y_columns].values
        y = y[self.history_length-len(y):]

        x = x.astype('float32')
        y = y.astype('float32')
        return x, y
    
class Future_Seq2SeqPredictTransform(Module):
    def __init__(self,x_columns,y_columns,history_length=720,n_step=1):
        """
        A transformation that directly predicts the output without any transformation.
        
        Args:
            x_columns (list): List of input feature column names.
            y_columns (list): List of output target column names.
        """
        super().__init__()
        self.x_columns = x_columns
        self.y_columns = y_columns
        self.history_length = history_length
        self.n_step=n_step
    def forward(self, df:pd.DataFrame):
        """
        Directly predict the output without any transformation.
        """
        df = df.copy()
        history_x = df[self.x_columns+self.y_columns].values
        history_x = history_x[:self.history_length]
        
        y = df[self.y_columns].values
        prompt = y[self.history_length-len(y)-self.n_step:-self.n_step]
        label = y[self.history_length-len(y):]

        history_x = history_x.astype('float32')
        prompt = prompt.astype('float32')
        label = label.astype('float32')
        return history_x, prompt, label

import pandas as pd
def get_db_columns_from_verbose_columns(column_pairs_excel_path,verbose_columns:list):
    excel = pd.ExcelFile(column_pairs_excel_path)
    add_columns_pair = pd.read_excel(excel,'GxjAdd')
    tishengji_columns_pair = pd.read_excel(excel,'GxjTishengji')
    all_pairs = pd.concat([add_columns_pair,tishengji_columns_pair],axis = 0)
    db_columns = all_pairs[all_pairs['verbose_name'].isin(verbose_columns)]
    return db_columns


    
from torch.nn import Module
from datetime import timedelta
import pandas as pd

class BaseEnd2EndPredictTransform(Module):
    def __init__(self, input_columns: list, label_columns: list, 
                 input_transform=None, label_transform=None, *args, **kwargs):
        """
        端到端预测转换基类
        
        参数:
            input_columns: 输入特征列名列表
            label_columns: 标签列名列表
            input_transform: 可选的输入数据转换函数
            label_transform: 可选的标签数据转换函数
        """
        super().__init__()
        self.input_columns = input_columns
        self.input_transform = input_transform
        self.label_columns = label_columns
        self.label_transform = label_transform
        
    def _get_input_and_label(self, df: pd.DataFrame):
        """子类必须实现此方法，返回输入和标签数据"""
        raise NotImplementedError("子类必须实现_get_input_and_label方法")
    
    def forward(self, df: pd.DataFrame):
        """数据转换前向传播"""
        df = df.copy()
        input_df, label_df = self._get_input_and_label(df)
        
        # 处理输入数据
        input = input_df[self.input_columns]
        self.input_df_columns = input.columns
        if self.input_transform is not None:
            input = self.input_transform(input)
        else:
            input = input.values.astype('float32')
        
        # 处理标签数据
        label = label_df[self.label_columns]
        self.label_df_columns = label.columns
        if self.label_transform is not None:
            label = self.label_transform(label)
        else:
            label = label.values.astype('float32')
        
        return input, label


class End2End_PredictTransform(BaseEnd2EndPredictTransform):
    """基于索引位置分割的转换类"""
    def __init__(self, input_columns: list, label_columns: list, 
                 history_length: int = 720, input_transform=None, label_transform=None,  *args, **kwargs):
        """
        参数:
            history_length: 历史数据长度（行数）
        """
        super().__init__(input_columns, label_columns,input_transform, label_transform, *args, **kwargs)
        self.history_length = history_length
        
    def _get_input_and_label(self, df: pd.DataFrame) :
        """按索引位置分割数据"""
        input_df = df.iloc[:self.history_length]
        # 标签从history_length开始到结束
        label_df = df.iloc[self.history_length:]
        return input_df, label_df


class TimeWindowEnd2EndPredictTransform(BaseEnd2EndPredictTransform):
    """基于时间窗口分割的转换类"""
    def __init__(self, input_columns: list, label_columns: list, 
                 history_length: timedelta = timedelta(hours=2),
                 time_column: str = 'timestamp', input_transform=None, label_transform=None,  *args, **kwargs):
        """
        参数:
            history_length: 历史数据时间长度（timedelta）
            time_column: 时间列名
        """
        super().__init__(input_columns, label_columns, input_transform, label_transform,*args, **kwargs)
        self.history_length = history_length
        self.time_column = time_column
        
    def _get_input_and_label(self, df: pd.DataFrame):
        """按时间窗口分割数据"""
        if self.time_column not in df.columns:
            raise KeyError(f"时间列 '{self.time_column}' 不存在。可用的列有: {list(df.columns)}")
            
        min_time = df[self.time_column].min()
        history_end = min_time + self.history_length
        
        input_df = df[df[self.time_column] <= history_end]
        label_df = df[df[self.time_column] > history_end]
        
        return input_df, label_df


    
class Prompt_Seq2SeqPredictTransform(Module):
    def __init__(self,encoder_columns:list,decoder_columns:list,label_columns:list,history_length=720,n_step=1):
        """
        Initialize the sequence-to-sequence prediction transform.
        
        Args:
            encoder_columns (list): List of column names to use as encoder input features.
            decoder_columns (list): List of column names to use as decoder input features.
            label_columns (list): List of column names to use as prediction targets/labels.
            history_length (int, optional): Number of historical time steps to use as context 
                                          for the encoder. Defaults to 720.
            n_step (int, optional): Prediction horizon (number of steps ahead to predict). 
                                  Defaults to 1.
        """
        super().__init__()
        self.encoder_columns = encoder_columns
        self.decoder_columns = decoder_columns
        self.label_columns = label_columns
        self.history_length = history_length
        self.n_step = n_step
    def forward(self, df:pd.DataFrame):
        """
        Process input DataFrame to generate encoder inputs, decoder inputs, and labels
        for sequence-to-sequence prediction.
        
        Args:
            df (pd.DataFrame): Input DataFrame containing time series data with all required columns.
            
        Returns:
            tuple: A tuple containing three elements:
                - encoder_input (np.ndarray): Encoder input features with shape (history_length, n_encoder_features)
                - decoder_input (np.ndarray): Decoder input features with shape (n_steps, n_decoder_features)
                - label (np.ndarray): Target values with shape (n_steps, n_labels)
        
        Note:
            - The encoder input uses the first `history_length` time steps
            - The decoder input and labels use the subsequent time steps
            - All outputs are converted to float32 numpy arrays
        """
        df = df.copy()

        encoder_input = df[self.encoder_columns].values
        encoder_input = encoder_input[:self.history_length].astype('float32')

        decoder_input = df[self.decoder_columns].values
        decoder_input = decoder_input[self.history_length-len(decoder_input):].astype('float32')

        label = df[self.label_columns].rolling(window=21).mean().values
        label = label[self.history_length-len(label):].astype('float32')

        return encoder_input, decoder_input, label


class Com_Prompt_Seq2SeqPredictTransform(Module):
    def __init__(self,
                 encoder_columns:list,
                 decoder_columns:list,
                 label_columns:list,
                 history_length = 720,
                 n_step = 0,
                 encoder_transform = None,
                 decoder_transform = None,
                 label_transform = None):
        
        super().__init__()
        self.encoder_columns = encoder_columns
        self.encoder_transform = encoder_transform

        self.decoder_columns = decoder_columns
        self.decoder_transform = decoder_transform

        self.label_columns = label_columns
        self.label_transform = label_transform

        self.history_length = history_length
        self.n_step = n_step+1



    def forward(self, df:pd.DataFrame):
        
        df = df.copy()

        encoder_input = df[self.encoder_columns]
        self.history_df_columns=encoder_input.columns
        encoder_input = encoder_input.iloc[:self.history_length]
        # print(encoder_input.shape)
        if self.encoder_transform is not None:
            encoder_input = self.encoder_transform(encoder_input) 
        else:
            encoder_input = encoder_input.values.astype('float32')
        
        decoder_input = df[self.decoder_columns]
        self.prompt_df_columns=decoder_input.columns
        decoder_input = decoder_input.iloc[self.history_length-len(decoder_input)-self.n_step:-self.n_step]
        # print(decoder_input.shape)

        if self.decoder_transform is not None:
            decoder_input = self.decoder_transform(decoder_input)
        else:
            decoder_input = decoder_input.values.astype('float32')


        label = df[self.label_columns]
        self.label_df_columns=label.columns
        label = label.iloc[self.history_length-len(label):]
        # print("label",label.shape)
        if self.label_transform is not None:
            label = self.label_transform(label)
        else:
            label = label.values.astype('float32')

        return encoder_input, decoder_input, label

        
def label2history_column(label_channels_index,label_columns,history_columns):
    '''
    Com_Prompt_Seq2SeqPredictTransform的一个辅助方法：用于将label column 与 history column 对齐
    输入 label columns 中序号，输出其在history columns中的序号 
    '''
    # 根据label_channels_index查找到label_columns中对应的db_column
    db_column=label_columns.to_list()[label_channels_index]
    # 根据db_column输出其在history_column中的index
    return history_columns.to_list().index(db_column)


from torch.nn import Module
import pandas as pd
class ResampleTransform(Module):
    '''
    使用pandas中自带的下采样方法进行下采样    
    '''
    def __init__(self,sample_rate='5min',sampling_interval = '5s'):
        super().__init__()
        
        self.sample_rate=sample_rate

        self.sampling_interval = sampling_interval
    def forward(self,df):
        temp_df =df.copy()
        start_time = pd.Timestamp("2025-07-01 00:00:00")
        n = len(temp_df)
        time_index = pd.date_range(start=start_time, periods=n, freq=self.sampling_interval)
        temp_df['timestamp'] = time_index
        temp_df.set_index('timestamp', inplace=True)
        downsampled_df = temp_df.resample(self.sample_rate).mean()
        aim_column_value = downsampled_df.to_numpy().astype('float32')
        return aim_column_value
    
def resample_df(df,sample_rate='5min',sampling_interval = '5s'):
    
    start_time = pd.Timestamp("2025-07-01 00:00:00")
    n = len(df)

    time_index = pd.date_range(start=start_time, periods=n, freq=sampling_interval)
    original_df = df.copy()
    original_df['timestamp'] = time_index
    
    # 创建时间索引的副本
    temp_df = df.copy()
    temp_df['timestamp'] = time_index
    temp_df.set_index('timestamp', inplace=True)
    
    # 执行降采样
    downsampled_df = temp_df.resample(sample_rate).mean()
    
    return original_df, downsampled_df.reset_index()