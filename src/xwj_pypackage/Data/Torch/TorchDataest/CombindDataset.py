from torch.utils.data import *
class TrasnformDataset(Dataset):
    def __init__(self, dataset, transform=None,*args,**kwargs):
        """
        Initialize the TrasnformDataset with a dataset and a transformation.
        
        Args:
            dataset (pd.DataFrame): The input dataset.
            transform (Module): The transformation to apply to the dataset.
        """
        self.dataset = dataset
        self.transform = transform
    def __len__(self):
        """
        Get the length of the dataset.
        
        Returns:
            int: The number of items in the dataset.
        """
        return len(self.dataset)
    def __getitem__(self, index):
        """
        Get an item from the dataset after applying the transformation.
        
        Args:
            index (int): The index of the item to retrieve.
        
        Returns:
            tuple: Transformed input features and target values.
        """
        out= self.dataset[index]
        if self.transform is not None:
            out= self.transform(out)
        return out