"""Phase 7 : seuil d'acceptation automatique sur vraie photo, choisi sur le split TUNE uniquement.

Probleme mesure en phase 6 : une photo saine jugee endommagee, avec une vue declaree coherente,
peut etre acceptee automatiquement (4 cas sur 100 dossiers vehide-test). Le seuil de detection
(0.525, environ 15 % de fausses alertes) reste utilise pour DECRIRE la photo ; ce script choisit un
second seuil, plus strict, en dessous duquel une photo ne peut pas fonder une acceptation
automatique (le dossier part en revue humaine).

Critere fixe AVANT la mesure (journalise dans docs/EVALUATION_LOG.md) :
    au plus 5 % de fausses alertes sur les pseudo-photos saines de tune ; seuil le plus bas qui le respecte.

Donnees : split train VehiDE, partie tune (meme coupe que tous les modeles : graine 0, 85/15),
pseudo-photos saines construites comme dans le notebook (random.Random(2)). La validation n'est pas lue.

Usage : python scripts/select_auto_gate.py
Sortie : models/vision_auto_gate.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vericlaim.vision_finetuned import FinetunedDamageModel  # noqa: E402
from vericlaim.vision_vehide import load_resized, training_crops  # noqa: E402

VEHIDE = ROOT / "data" / "vehide"
MODEL = ROOT / "models" / "vehide_finetuned"
OUT = ROOT / "models" / "vision_auto_gate.json"
TARGET_FPR_AUTO = 0.05


def split_names(annos: dict, n: int = 11621) -> tuple[list[str], list[str]]:
    """Copie de scripts/train_vehide_v2.split_names (meme coupe fit / tune)."""
    names = sorted(annos)
    random.Random(0).shuffle(names)
    names = names[:n]
    cut = int(0.85 * len(names))
    return names[:cut], names[cut:]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--images", type=int, default=0, help="0 = tout le split tune (diagnostic rapide sinon)")
    args = ap.parse_args()

    annos = json.loads((VEHIDE / "0Train_via_annos.json").read_text("utf-8"))
    _, tune = split_names(annos)
    if args.images:
        tune = tune[: args.images]
    img_dir = VEHIDE / "image" / "image"
    model = FinetunedDamageModel(MODEL, threads=args.threads)
    rng = random.Random(2)

    pos_scores, clean_scores = [], []
    t0 = time.time()
    for k, name in enumerate(tune, 1):
        try:
            img, scale = load_resized(img_dir / name)
        except Exception:
            continue
        _, _, neg = training_crops(img, scale, annos[name]["regions"], rng)
        pos_scores.append(model.analyse(img)["score"])
        if neg:
            clean_scores.append(model.analyse(neg[0])["score"])
        if k % 200 == 0:
            print(f"  {k}/{len(tune)} ({time.time() - t0:.0f} s)", flush=True)

    sp, sn = np.array(pos_scores), np.array(clean_scores)
    base = model.threshold
    q = float(np.quantile(sn, 1 - TARGET_FPR_AUTO))
    gate = round(max(base, min(0.995, q + 0.005)), 3)

    def rates(th):
        return {"threshold": th, "recall": round(float((sp >= th).mean()), 4),
                "fpr_clean": round(float((sn >= th).mean()), 4)}

    out = {
        "purpose": "seuil minimal du score photo pour qu'une photo fonde une acceptation automatique",
        "criterion_fixed_in_advance": f"fpr_clean <= {TARGET_FPR_AUTO} sur tune, seuil le plus bas",
        "model_pt_sha256": hashlib.sha256(MODEL.with_suffix(".pt").read_bytes()).hexdigest(),
        "data": "VehiDE train, partie tune (graine 0, 85/15), pseudo-photos saines random.Random(2)",
        "n_damaged": int(len(sp)), "n_clean": int(len(sn)),
        "detection_threshold": rates(base),
        "auto_threshold": gate,
        "at_auto_threshold": rates(gate),
        "elapsed_s": round(time.time() - t0, 1),
    }
    if args.images:
        print(json.dumps(out, indent=1))
        print("(diagnostic partiel : rien n'est ecrit)")
        return
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
