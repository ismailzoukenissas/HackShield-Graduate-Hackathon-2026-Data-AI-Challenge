"""Construit notebooks/vehide_finetune_colab.ipynb (cellules ci-dessous)."""
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(keepends=True)})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(keepends=True)})


md(r"""
# VeriClaim - fine-tuning du modele de vision VehiDE sur GPU (Google Colab)

Equipe AIAC24. Ce notebook re-entraine **de bout en bout** un reseau (EfficientNet-B0 pre-entraine sur ImageNet) pour detecter les dommages automobiles sur VehiDE. Il remplace l'approche actuelle (reseau fige + classifieurs lineaires, entrainable sur CPU).

**Protocole anti-fuite (identique au modele actuel)**
- seul le split **train** de VehiDE est lu, avec la **meme coupe** que le modele actuel : 85 % *fit* (apprentissage) / 15 % *tune* (reglage), graine 0 ;
- le split officiel de **validation n'est jamais lu dans ce notebook** ; il sera evalue une seule fois, en local, apres commit et push du modele gele ;
- epoque, regle d'agregation et seuil photo sont choisis **sur tune**, avec le critere fixe d'avance : **au plus 15 % de fausses alertes** sur les pseudo-photos saines de tune, rappel maximal ;
- le nouveau modele n'est adopte que s'il bat le modele actuel sur tune (reference : rappel 0.635 a 14.2 % de fausses alertes, AUC photo 0.842).

**Execution** : `Execution > Modifier le type d'execution > GPU (T4)`, puis executer les cellules dans l'ordre. Duree : environ 45 a 75 minutes.

**A rapporter a la fin** : `vehide_finetuned.pt` et `vehide_finetuned.json`, a placer dans `models/` du depot.
""")

code(r"""
# 1. Verification du GPU et parametres
import os, sys, time, json, random, hashlib, io, glob
import numpy as np
import torch

SMOKE = os.environ.get("VERICLAIM_SMOKE") == "1"   # essai rapide local (CPU, quelques images)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print("torch", torch.__version__, "| device :", DEVICE, "|", torch.cuda.get_device_name(0) if DEVICE == "cuda" else "")
if DEVICE != "cuda" and not SMOKE:
    raise SystemExit("Aucun GPU : Execution > Modifier le type d'execution > GPU (T4)")

ARCH = "efficientnet_b0"     # "convnext_tiny" possible (plus lourd : ~56 Mo)
EPOCHS = 1 if SMOKE else 6
IMAGES_PER_BATCH = 4 if SMOKE else 12     # chaque image donne ~10 decoupes
LR = 3e-4
TARGET_FPR = 0.15
SEED = 0
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
""")

md(r"""
## 2. Telechargement de VehiDE (Kaggle)

Votre identifiant et votre cle Kaggle sont demandes au clavier (ou lus dans les *Secrets* Colab `KAGGLE_USERNAME` / `KAGGLE_KEY`). Ils ne sont **ni affiches, ni enregistres dans le notebook**. Ne les collez jamais dans une cellule de code.
""")

code(r"""
# 2. Donnees VehiDE
DATA_SLUG = "hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection"
LOCAL = os.environ.get("VERICLAIM_VEHIDE_DIR")          # essai local : dossier data/vehide existant
if LOCAL:
    ROOT_DATA = LOCAL
else:
    if not os.environ.get("KAGGLE_KEY"):
        try:
            from google.colab import userdata
            os.environ["KAGGLE_USERNAME"] = userdata.get("KAGGLE_USERNAME")
            os.environ["KAGGLE_KEY"] = userdata.get("KAGGLE_KEY")
        except Exception:
            from getpass import getpass
            os.environ["KAGGLE_USERNAME"] = input("Nom d'utilisateur Kaggle (celui de kaggle.com/<nom>) : ").strip()
            os.environ["KAGGLE_KEY"] = getpass("Valeur de la cle API Kaggle (masquee) : ").strip()
    # nouveaux jetons Kaggle (KGAT_...) : lus via KAGGLE_API_TOKEN ; anciennes cles : KAGGLE_USERNAME + KAGGLE_KEY
    os.environ.setdefault("KAGGLE_API_TOKEN", os.environ["KAGGLE_KEY"])
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "kagglehub"], check=True)
    import kagglehub
    ROOT_DATA = kagglehub.dataset_download(DATA_SLUG)

train_json = glob.glob(os.path.join(ROOT_DATA, "**", "0Train_via_annos.json"), recursive=True)[0]
annos = json.load(open(train_json, encoding="utf-8"))
first = sorted(annos)[0]
IMG_DIR = os.path.dirname(glob.glob(os.path.join(ROOT_DATA, "**", first), recursive=True)[0])
print("annotations train :", len(annos), "| images :", IMG_DIR)
""")

code(r'''
# 3. Fonctions identiques a vericlaim/vision_vehide.py (decoupes, grille, masques, agregation)
from PIL import Image, ImageDraw

CLASSES_VI = ["tray_son", "mop_lom", "rach", "mat_bo_phan", "be_den", "thung", "vo_kinh"]
CLASS_EN = {"tray_son": "scratch", "mop_lom": "dent", "rach": "tear", "mat_bo_phan": "missing_part",
            "be_den": "broken_lamp", "thung": "puncture", "vo_kinh": "broken_glass"}
MAX_SIDE, INPUT = 800, 224
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

def resize_img(img):
    img = img.convert("RGB")
    scale = min(1.0, MAX_SIDE / max(img.size))
    if scale < 1.0:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.BILINEAR)
    return img, scale

def grid_boxes(w, h):
    boxes = [(0, 0, w, h)]
    for n in (2, 3):
        bw, bh = w / n, h / n
        boxes += [(round(i * bw), round(j * bh), round((i + 1) * bw), round((j + 1) * bh))
                  for j in range(n) for i in range(n)]
    return boxes

def damage_mask(regions, size, scale):
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    for r in regions:
        pts = [(x * scale, y * scale) for x, y in zip(r["all_x"], r["all_y"])]
        if len(pts) >= 3:
            d.polygon(pts, fill=255)
    return mask

def training_crops(img, scale, regions, rng, neg_per_image=3, margin=0.1, min_side=24):
    """Copie exacte de vision_vehide.training_crops (memes pseudo-photos saines que le modele actuel)."""
    w, h = img.size
    pos, labels, sizes = [], [], []
    for r in regions:
        if r.get("class") not in CLASSES_VI or len(r["all_x"]) < 3:
            continue
        x0, x1 = min(r["all_x"]) * scale, max(r["all_x"]) * scale
        y0, y1 = min(r["all_y"]) * scale, max(r["all_y"]) * scale
        mx, my = (x1 - x0) * margin, (y1 - y0) * margin
        box = (max(0, int(x0 - mx)), max(0, int(y0 - my)), min(w, int(x1 + mx)), min(h, int(y1 + my)))
        if box[2] - box[0] < min_side or box[3] - box[1] < min_side:
            continue
        pos.append(img.crop(box)); labels.append(CLASSES_VI.index(r["class"]))
        sizes.append((box[2] - box[0], box[3] - box[1]))
    neg = []
    if sizes:
        mask = np.asarray(damage_mask(regions, (w, h), scale)) > 0
        for _ in range(neg_per_image):
            for _try in range(25):
                bw, bh = rng.choice(sizes)
                bw, bh = max(min_side * 2, min(w, bw)), max(min_side * 2, min(h, bh))
                if bw >= w or bh >= h:
                    break
                x, y = rng.randint(0, w - bw), rng.randint(0, h - bh)
                if mask[y:y + bh, x:x + bw].mean() < 0.02:
                    neg.append(img.crop((x, y, x + bw, y + bh)))
                    break
    return pos, labels, neg

def _parents():
    par = {}
    for j in range(3):
        for i in range(3):
            qs = []
            for qj in range(2):
                for qi in range(2):
                    ox = min((i + 1) / 3, (qi + 1) / 2) - max(i / 3, qi / 2)
                    oy = min((j + 1) / 3, (qj + 1) / 2) - max(j / 3, qj / 2)
                    if ox > 0 and oy > 0:
                        qs.append(1 + qj * 2 + qi)
            par[5 + j * 3 + i] = qs
    return par
PARENTS = _parents()
def agg_overlap(S):
    S = np.atleast_2d(S)
    best = np.minimum(S[:, 1:5].max(axis=1), S[:, 0])
    for c, qs in PARENTS.items():
        best = np.maximum(best, np.minimum(S[:, c], S[:, qs].max(axis=1)))
    return best
AGGREGATIONS = {"max": lambda S: np.atleast_2d(S).max(axis=1),
                "second": lambda S: np.sort(np.atleast_2d(S), axis=1)[:, -2],
                "overlap": agg_overlap}

def to_tensor(crops):
    arr = np.stack([(np.asarray(c.convert("RGB").resize((INPUT, INPUT), Image.BILINEAR), dtype=np.float32) / 255.0
                     - MEAN) / STD for c in crops]).transpose(0, 3, 1, 2)
    return torch.from_numpy(arr)
''')

code(r"""
# 4. Meme coupe fit / tune que le modele actuel (le split validation n'est pas lu)
names = sorted(annos)
random.Random(0).shuffle(names)
names = names[:11621]
cut = int(0.85 * len(names))
fit_names, tune_names = names[:cut], names[cut:]
if SMOKE:
    fit_names, tune_names = fit_names[:24], tune_names[:12]
print("fit :", len(fit_names), "| tune :", len(tune_names))

# Images reduites (800 px) gardees en memoire au format JPEG pour accelerer les epoques
from concurrent.futures import ThreadPoolExecutor
def load_one(name):
    try:
        img, scale = resize_img(Image.open(os.path.join(IMG_DIR, name)))
    except Exception:
        return name, None
    buf = io.BytesIO(); img.save(buf, format="JPEG", quality=95)
    return name, (buf.getvalue(), scale, img.size)
t0 = time.time()
with ThreadPoolExecutor(8) as ex:
    CACHE = {n: v for n, v in ex.map(load_one, fit_names + tune_names) if v is not None}
print(f"{len(CACHE)} images en memoire ({time.time() - t0:.0f} s, {sum(len(v[0]) for v in CACHE.values()) / 1e9:.2f} Go)")
def get_img(name):
    data, scale, _ = CACHE[name]
    return Image.open(io.BytesIO(data)).convert("RGB"), scale
""")

code(r"""
# 5. Jeu d'apprentissage : une image -> decoupes endommagees (avec type), saines, et zones de grille
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as T

AUG = T.Compose([T.RandomHorizontalFlip(), T.ColorJitter(0.25, 0.25, 0.2, 0.03)])

class FitImages(Dataset):
    def __init__(self, names, epoch_seed):
        self.names = [n for n in names if n in CACHE]
        self.seed = epoch_seed
    def __len__(self):
        return len(self.names)
    def __getitem__(self, i):
        rng = random.Random(self.seed * 1_000_003 + i)
        name = self.names[i]
        img, scale = get_img(name)
        regions = annos[name]["regions"]
        w, h = img.size
        crops, dmg, typ = [], [], []
        # decoupes annotees (marge aleatoire) : endommagees, avec leur type
        good = [r for r in regions if r.get("class") in CLASSES_VI and len(r["all_x"]) >= 3]
        for r in rng.sample(good, min(6, len(good))):
            x0, x1 = min(r["all_x"]) * scale, max(r["all_x"]) * scale
            y0, y1 = min(r["all_y"]) * scale, max(r["all_y"]) * scale
            m = rng.uniform(0.05, 0.3)
            mx, my = (x1 - x0) * m, (y1 - y0) * m
            box = (max(0, int(x0 - mx)), max(0, int(y0 - my)), min(w, int(x1 + mx)), min(h, int(y1 + my)))
            if box[2] - box[0] >= 24 and box[3] - box[1] >= 24:
                crops.append(img.crop(box)); dmg.append(1.0); typ.append(CLASSES_VI.index(r["class"]))
        # decoupes saines (meme procede que le modele actuel)
        _, _, neg = training_crops(img, scale, regions, rng, neg_per_image=2)
        for c in neg:
            crops.append(c); dmg.append(0.0); typ.append(-1)
        # zones de la grille d'inference : saines (< 2 %) ou endommagees (>= 15 %)
        mask = np.asarray(damage_mask(regions, (w, h), scale)) > 0
        cells = [(b, mask[b[1]:b[3], b[0]:b[2]].mean()) for b in grid_boxes(w, h)]
        clean = [b for b, f in cells if f < 0.02]
        hurt = [b for b, f in cells if f >= 0.15]
        for b in rng.sample(clean, min(2, len(clean))):
            crops.append(img.crop(b)); dmg.append(0.0); typ.append(-1)
        for b in rng.sample(hurt, min(2, len(hurt))):
            crops.append(img.crop(b)); dmg.append(1.0); typ.append(-1)
        if not crops:
            return torch.zeros(0, 3, INPUT, INPUT), torch.zeros(0), torch.zeros(0, dtype=torch.long)
        crops = [AUG(c) for c in crops]
        return to_tensor(crops), torch.tensor(dmg), torch.tensor(typ, dtype=torch.long)

def collate(batch):
    return (torch.cat([b[0] for b in batch]), torch.cat([b[1] for b in batch]), torch.cat([b[2] for b in batch]))

x, d, t = FitImages(fit_names, 0)[0]
print("exemple : ", x.shape, "decoupes ; endommagees :", int(d.sum()), "; avec type :", int((t >= 0).sum()))
""")

code(r"""
# 6. Reseau : EfficientNet-B0 (ImageNet) + tete dommage (1) + tete type (7). Identique a vericlaim/vision_finetuned.py
from torch import nn
from torchvision import models

def build_network(arch, pretrained=True):
    if arch == "efficientnet_b0":
        net = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None)
        dim = net.classifier[1].in_features; net.classifier = nn.Identity()
    elif arch == "convnext_tiny":
        net = models.convnext_tiny(weights=models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1 if pretrained else None)
        dim = net.classifier[2].in_features; net.classifier[2] = nn.Identity()
    else:
        raise ValueError(arch)
    class DamageNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = net
            self.damage = nn.Linear(dim, 1)
            self.dtype = nn.Linear(dim, len(CLASSES_VI))
        def forward(self, x):
            f = self.backbone(x)
            return self.damage(f).squeeze(1), self.dtype(f)
    return DamageNet()

model = build_network(ARCH).to(DEVICE)
print(sum(p.numel() for p in model.parameters()) / 1e6, "M parametres")
""")

code(r"""
# 7. Mesures sur tune (aucune image de validation) : zones, types, et niveau photo
from sklearn.metrics import roc_auc_score, f1_score

@torch.no_grad()
def probs(crops, bs=128):
    model.eval()
    pd, pt = [], []
    for i in range(0, len(crops), bs):
        with torch.autocast(DEVICE, enabled=DEVICE == "cuda"):
            d, t = model(to_tensor(crops[i:i + bs]).to(DEVICE))
        pd.append(torch.sigmoid(d.float()).cpu().numpy()); pt.append(torch.softmax(t.float(), 1).cpu().numpy())
    return np.concatenate(pd), np.concatenate(pt)

def evaluate_tune():
    rng = random.Random(2)                      # meme graine que pour le modele actuel (pseudo-photos saines)
    S_pos, S_neg, P, N, Y, TP = [], [], [], [], [], []
    for name in tune_names:
        if name not in CACHE:
            continue
        img, scale = get_img(name)
        pos, labels, neg = training_crops(img, scale, annos[name]["regions"], rng)
        grid = [img.crop(b) for b in grid_boxes(*img.size)]
        batch = grid + pos + neg + ([neg[0].crop(b) for b in grid_boxes(*neg[0].size)] if neg else [])
        pd, pt = probs(batch)
        S_pos.append(pd[:14])
        k = 14
        P.append(pd[k:k + len(pos)]); TP.append(pt[k:k + len(pos)]); Y += labels; k += len(pos)
        N.append(pd[k:k + len(neg)]); k += len(neg)
        if neg:
            S_neg.append(pd[k:k + 14])
    S_pos, S_neg = np.stack(S_pos), np.stack(S_neg)
    P, N, TP, Y = np.concatenate(P), np.concatenate(N), np.concatenate(TP), np.array(Y)
    out = {"patch_auc": float(roc_auc_score(np.r_[np.ones(len(P)), np.zeros(len(N))], np.r_[P, N])),
           "type_macro_f1": float(f1_score(Y, TP.argmax(1), average="macro")) if len(Y) else 0.0, "rules": []}
    for rule, fn in AGGREGATIONS.items():
        sp, sn = fn(S_pos), fn(S_neg)
        th = round(float(min(0.99, max(0.5, np.quantile(sn, 1 - TARGET_FPR)))) + 0.005, 3)
        out["rules"].append({"aggregation": rule, "threshold": th, "recall": float((sp >= th).mean()),
                             "fpr": float((sn >= th).mean()),
                             "auc": float(roc_auc_score(np.r_[np.ones(len(sp)), np.zeros(len(sn))], np.r_[sp, sn]))})
    ok = [r for r in out["rules"] if r["fpr"] <= TARGET_FPR]
    # si aucune regle ne respecte l'objectif (tres peu d'images), on garde la plus prudente
    out["best"] = (max(ok, key=lambda r: (r["recall"], -r["fpr"])) if ok
                   else min(out["rules"], key=lambda r: (r["fpr"], -r["recall"])))
    return out
""")

code(r"""
# 8. Entrainement (choix de la meilleure epoque sur tune : rappel a <= 15 % de fausses alertes)
opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
steps_per_epoch = (len(fit_names) + IMAGES_PER_BATCH - 1) // IMAGES_PER_BATCH
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=EPOCHS * steps_per_epoch, pct_start=0.15)
scaler = torch.amp.GradScaler(enabled=DEVICE == "cuda")
bce, ce = nn.BCEWithLogitsLoss(), nn.CrossEntropyLoss()
history, best_state, best_key = [], None, None
workers = 0 if SMOKE else min(4, os.cpu_count() or 2)

for epoch in range(EPOCHS):
    model.train()
    loader = DataLoader(FitImages(fit_names, epoch + 1), batch_size=IMAGES_PER_BATCH, shuffle=True,
                        num_workers=workers, collate_fn=collate, persistent_workers=False)
    t0, tot, n = time.time(), 0.0, 0
    for step, (x, d, t) in enumerate(loader):
        if len(x) == 0:
            continue
        x, d, t = x.to(DEVICE, non_blocking=True), d.to(DEVICE), t.to(DEVICE)
        with torch.autocast(DEVICE, enabled=DEVICE == "cuda"):
            ld, lt = model(x)
            loss = bce(ld.float(), d)
            m = t >= 0
            if m.any():
                loss = loss + ce(lt[m].float(), t[m])
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sched.step()
        tot += loss.item(); n += 1
        if step % 100 == 0:
            print(f"  epoque {epoch + 1} pas {step}/{steps_per_epoch} perte {tot / max(n, 1):.4f} ({time.time() - t0:.0f} s)", flush=True)
    ev = evaluate_tune()
    b = ev["best"]
    history.append({"epoch": epoch + 1, "loss": tot / max(n, 1), **{k: ev[k] for k in ("patch_auc", "type_macro_f1")},
                    "best_rule": b})
    print(f"epoque {epoch + 1} : perte {tot / max(n, 1):.4f} | tune AUC zones {ev['patch_auc']:.3f} | "
          f"macro-F1 type {ev['type_macro_f1']:.3f} | photo {b}", flush=True)
    key = (b["fpr"] <= TARGET_FPR, b["recall"], -b["fpr"])
    if best_key is None or key > best_key:
        best_key, best_state, best_eval, best_epoch = key, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}, ev, epoch + 1
print("meilleure epoque (tune) :", best_epoch, best_eval["best"])
""")

code(r"""
# 9. Comparaison avec le modele actuel (reference publiee, mesuree sur le meme split tune)
REF = {"recall": 0.635, "fpr": 0.142, "auc": 0.842}
b = best_eval["best"]
print("modele actuel  : rappel %.3f | fausses alertes %.3f | AUC photo %.3f" % (REF["recall"], REF["fpr"], REF["auc"]))
print("fine-tuning    : rappel %.3f | fausses alertes %.3f | AUC photo %.3f (regle %s, seuil %.3f)"
      % (b["recall"], b["fpr"], b["auc"], b["aggregation"], b["threshold"]))
ADOPT = b["recall"] > REF["recall"] and b["fpr"] <= TARGET_FPR
print("=> A ADOPTER (meilleur sur tune)" if ADOPT else "=> NE PAS ADOPTER : le modele actuel reste meilleur sur tune")
""")

code(r"""
# 10. Export : poids (float16) + metadonnees -> a placer dans models/ du depot
model.load_state_dict(best_state)
torch.save({k: v.half() for k, v in best_state.items()}, "vehide_finetuned.pt")
meta = {
    "model": "vehide-finetuned", "arch": ARCH, "image_threshold": b["threshold"], "aggregation": b["aggregation"],
    "adopt_on_tune": bool(ADOPT), "classes_vi": CLASSES_VI, "classes_en": [CLASS_EN[c] for c in CLASSES_VI],
    "training": {"vehide_split": "train (0Train_via_annos.json) uniquement ; validation non lue",
                 "fit_images": len(fit_names), "tune_images": len(tune_names), "shuffle_seed": 0, "seed": SEED,
                 "epochs": EPOCHS, "best_epoch": best_epoch, "lr": LR, "images_per_batch": IMAGES_PER_BATCH,
                 "pretrained": "torchvision ImageNet", "target_fpr_tune": TARGET_FPR, "smoke": SMOKE,
                 "device": torch.cuda.get_device_name(0) if DEVICE == "cuda" else "cpu", "torch": torch.__version__},
    "tune_metrics": {"patch_auc": round(best_eval["patch_auc"], 4), "type_macro_f1": round(best_eval["type_macro_f1"], 4),
                     "image_recall": round(b["recall"], 4), "image_fpr_clean": round(b["fpr"], 4), "image_auc": round(b["auc"], 4)},
    "selection_table_tune": best_eval["rules"], "history": history,
    "reference_current_model_tune": REF,
}
json.dump(meta, open("vehide_finetuned.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
for f in ("vehide_finetuned.pt", "vehide_finetuned.json"):
    print(f, os.path.getsize(f) // 1024, "Ko | SHA-256", hashlib.sha256(open(f, "rb").read()).hexdigest())
""")

code(r"""
# 11. Recuperer les deux fichiers
# - Colab dans le navigateur : la cellule ci-dessous les telecharge ;
# - VS Code + extension Colab : panneau des fichiers du serveur Colab, ou copie vers Google Drive (decommenter).
try:
    from google.colab import files
    files.download("vehide_finetuned.pt"); files.download("vehide_finetuned.json")
except Exception as exc:
    print("Telechargement direct indisponible :", exc)
# from google.colab import drive; drive.mount("/content/drive")
# import shutil; [shutil.copy(f, "/content/drive/MyDrive/") for f in ("vehide_finetuned.pt", "vehide_finetuned.json")]
""")

nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
print("->", OUT)
