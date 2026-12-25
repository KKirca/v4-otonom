"""K-12: tek goruntulu (yalniz sonra) hasar modeli. ImageNet on egitimli ResNet-34 govdeli U-Net.

Girdi 0-1 araliginda RGB (post / 255), cikti logit; ImageNet normalizasyonu modelin icinde yapilir, boylece
dr.teshis / scripts.teshis.olasilik ayni girdiyle calisir. Projenin eski agirliklari (post_best, ...) YUKLENMEZ.
"""
import torch
import torch.nn as nn

ORT, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


class TemizModel(nn.Module):
    def __init__(self, on_egitim=None):
        """on_egitim: None (bos, sonradan state_dict yuklenecek) ya da "imagenet" (egitim baslangici)."""
        super().__init__()
        if on_egitim not in (None, "imagenet"):
            raise ValueError("Yalniz ImageNet on egitimi kullanilabilir: {}".format(on_egitim))
        import segmentation_models_pytorch as smp
        self.ag = smp.Unet("resnet34", encoder_weights=on_egitim, in_channels=3, classes=1)
        self.register_buffer("ort", torch.tensor(ORT).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor(STD).view(1, 3, 1, 1))

    def forward(self, x):
        return self.ag((x - self.ort) / self.std)

    def gruplar(self, lr, lr_govde):
        govde = list(self.ag.encoder.parameters())
        k = {id(p) for p in govde}
        return [{"params": govde, "lr": lr_govde}, {"params": [p for p in self.parameters() if id(p) not in k], "lr": lr}]


def yukle(yol, dev):
    m = TemizModel()
    m.load_state_dict(torch.load(yol, map_location=dev, weights_only=True))
    return m.to(dev).eval()
