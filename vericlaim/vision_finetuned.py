"""Modele de vision VehiDE ré-entraine de bout en bout (fine-tuning sur GPU, Google Colab).

Entraine par notebooks/vehide_finetune_colab.ipynb, puis rapatrie dans models/ :
- vehide_finetuned.pt   : poids (state_dict PyTorch, charge avec weights_only=True : pas de code execute)
- vehide_finetuned.json : architecture, seuil, regle d'agregation, metriques de reglage (tune)

Meme interface que le modele lineaire (vision_vehide.VehideDamageModel) : la photo est
analysee en 14 zones (image entiere, 2x2, 3x3) ; le reseau donne pour chaque zone une
probabilite de dommage et une distribution sur les 7 types VehiDE.
L'inference fonctionne sur CPU (le GPU ne sert qu'a l'entrainement).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from .vision import DamagePrediction
from .vision_vehide import (AGGREGATIONS, CLASS_EN, CLASSES_VI, INPUT, MODERATE_LABELS, SEVERE_LABELS,
                            grid_boxes, load_resized)

MODEL_NAME = "vehide-finetuned"
ARCHS = ("efficientnet_b0", "convnext_tiny")


def build_network(arch: str):
    """Reseau torchvision + deux tetes (dommage : 1 sortie ; type : 7 sorties). Identique au notebook."""
    import torch
    from torch import nn
    from torchvision import models

    if arch == "efficientnet_b0":
        net = models.efficientnet_b0(weights=None)
        dim = net.classifier[1].in_features
        net.classifier = nn.Identity()
    elif arch == "convnext_tiny":
        net = models.convnext_tiny(weights=None)
        dim = net.classifier[2].in_features
        net.classifier[2] = nn.Identity()
    else:
        raise ValueError(f"architecture inconnue : {arch}")

    class DamageNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = net
            self.damage = nn.Linear(dim, 1)
            self.dtype = nn.Linear(dim, len(CLASSES_VI))

        def forward(self, x: "torch.Tensor"):
            f = self.backbone(x)
            return self.damage(f).squeeze(1), self.dtype(f)

    return DamageNet()


class FinetunedDamageModel:
    name = MODEL_NAME

    def __init__(self, path: str | Path, threads: int | None = None):
        import torch

        if threads:
            torch.set_num_threads(threads)
        path = Path(path)
        self.meta = json.loads(path.with_suffix(".json").read_text("utf-8"))
        self.threshold = float(self.meta["image_threshold"])
        self.aggregation = self.meta.get("aggregation", "max")
        self.torch = torch
        self.net = build_network(self.meta["arch"])
        state = torch.load(path.with_suffix(".pt"), map_location="cpu", weights_only=True)
        self.net.load_state_dict({k: v.float() for k, v in state.items()})
        self.net.eval()
        self.mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        self.std = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    # ---- probabilites par decoupe (utilisees aussi par scripts/eval_vehide.py)
    def crop_probs(self, crops: list[Image.Image], batch: int = 32) -> tuple[np.ndarray, np.ndarray]:
        pd, pt = [], []
        for i in range(0, len(crops), batch):
            arr = np.stack([(np.asarray(c.convert("RGB").resize((INPUT, INPUT), Image.BILINEAR),
                                        dtype=np.float32) / 255.0 - self.mean) / self.std
                            for c in crops[i:i + batch]]).transpose(0, 3, 1, 2)
            with self.torch.inference_mode():
                d, t = self.net(self.torch.from_numpy(arr))
            pd.append(self.torch.sigmoid(d).numpy())
            pt.append(self.torch.softmax(t, dim=1).numpy())
        if not pd:
            return np.zeros(0, dtype=np.float32), np.zeros((0, len(CLASSES_VI)), dtype=np.float32)
        return np.concatenate(pd), np.concatenate(pt)

    def analyse(self, img: Image.Image) -> dict:
        p_dmg, p_type = self.crop_probs([img.crop(b) for b in grid_boxes(*img.size)])
        hit = p_dmg >= self.threshold
        score = float(AGGREGATIONS[self.aggregation](p_dmg)[0])
        damaged = score >= self.threshold
        labels: list[str] = []
        if damaged and hit.any():
            agg = (p_type[hit] * p_dmg[hit, None]).sum(axis=0)
            agg /= agg.sum()
            labels = [CLASS_EN[CLASSES_VI[i]] for i in np.argsort(agg)[::-1] if agg[i] >= 0.2][:3]
        return {"score": score, "damaged": bool(damaged), "labels": labels,
                "fraction": float(hit[1:].mean()), "p_type_full": p_type[0]}

    def predict(self, image_path: str) -> DamagePrediction:
        img, _ = load_resized(image_path)
        a = self.analyse(img)
        if not a["damaged"]:
            severity = "none"
        elif set(a["labels"]) & SEVERE_LABELS or a["fraction"] > 0.5:
            severity = "severe"
        elif set(a["labels"]) & MODERATE_LABELS:
            severity = "moderate"
        else:
            severity = "minor"
        conf = 0.5 + 0.5 * abs(a["score"] - self.threshold) / max(self.threshold, 1 - self.threshold)
        return DamagePrediction(damaged=a["damaged"], severity=severity, zones=[], labels=a["labels"],
                                confidence=round(min(1.0, conf), 3), model_name=MODEL_NAME,
                                score=round(float(a["score"]), 4))
