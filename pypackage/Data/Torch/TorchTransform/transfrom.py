from torch import nn
import torch
class ParallelTransform(nn.Module):
    '''
    transform的输出为numpy或者数值list
    '''
    def __init__(self,transform_list=[],dim=-1, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.transform_list=transform_list
        self.dim=dim
    # def forward(self,x):
    #     out_list=[]
    #     for transform in self.transform_list:
    #         out_list.append(torch.tensor(transform(x)))
    #     return torch.concat(out_list,dim=self.dim)
    def forward(self,x):
        out_list=[]
        for transform in self.transform_list:
            # print(type(x))
            temp_x=transform(x)
            if not isinstance(temp_x,torch.Tensor):
                temp_x=torch.tensor(temp_x)
            out_list.append(temp_x)
        return torch.concat(out_list,dim=self.dim)
    
class DatasetShunt(torch.nn.Module):
    '''
    dataset 分为两个部分，第一部分为数据，其他部分为其他补充信息
    '''
    def __init__(self,datatransform,mode='train',*args, **kwargs):
        super().__init__(*args, **kwargs)
        self.datatransform=datatransform
        self.mode=mode
    def forward(self,x):
        data=x[0]
        other=x[1:]
        data=self.datatransform(data)
        if self.mode=='train':
            return data
        else:
            return data,other