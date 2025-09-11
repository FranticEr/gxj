import torch 
import pytorch_lightning as pl
class LiaoweiPredictor(pl.LightningModule):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.model=torch.nn.Linear(2,1,bias=False)
        self.loss_fn=torch.nn.MSELoss()
    def configure_optimizers(self):
        return torch.optim.Adam(self.parameters())
    def forward(self,x):
        return self.model(x)
    def training_step(self,batch, *args, **kwargs):
        x,y=batch
        predict=self(x)
        loss=self.loss_fn(predict,y)
        self.log('train_loss',loss,prog_bar=True)
        return {"loss":loss}
    def validation_step(self, batch,*args, **kwargs):
        x,y=batch
        predict=self(x)
        # print(y.shape,predict.shape)
        loss=self.loss_fn(predict, y)
        self.log('val_loss',loss,prog_bar=True)
        self.log('val_l1_loss',torch.nn.L1Loss()(predict,y),prog_bar=True)
        return {"val_loss":loss}