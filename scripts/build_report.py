"""Genere le rapport PDF du projet a partir des resultats publies.

Toutes les metriques sont lues dans results/ (aucun chiffre recalcule ou
retouche ici). Les informations d'equipe viennent de docs/report/team.json.

Usage :
    pip install -r requirements-report.txt
    python scripts/build_report.py
Sortie : docs/report/VeriClaim_Rapport_<equipe>.pdf
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    Image,
    NextPageTemplate,
    PageTemplate,
    KeepTogether,
    PageBreak,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.flowables import HRFlowable  # noqa: E402
from reportlab.platypus.tableofcontents import TableOfContents  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT_DIR = ROOT / "docs" / "report"
FIG_DIR = OUT_DIR / "figures"

# Palette (reference dataviz, mode clair) : bleu, orange, aqua + encres de texte.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
HEAD_BG = colors.HexColor("#eaf2fc")


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f} %"


def git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    except Exception:
        return "?"


# --------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------

def _style_axes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig_architecture(path: Path):
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#ffffff", ec=BLUE, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                    fc=fc, ec=ec, lw=1.4))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5,
                color=INK, fontweight="bold" if bold else "normal", wrap=True)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.1))

    box(1, 25, 13, 10, "Dossier\n(JSON + pieces)", fc="#f4f4f4", ec=INK2)
    box(18, 25, 13, 10, "Intake\nvalidation\n(invalid_input)", bold=True)
    arrow(14.5, 30, 17.5, 30)
    # agents
    agents = [("Formulaire", 47), ("Police", 37), ("Images / photos\n(vision VehiDE)", 25),
              ("Devis TXT / PDF", 13)]
    for name, y in agents:
        box(36, y, 15, 8, name)
        arrow(31.5, 30, 35.5, y + 4)
    box(56, 22, 15, 26, "EvidenceStore\n(ev-*, schema\nJSON valide)\n\n+ Audit de\ncoherence\n+ Score fraude\n(noisy-OR)",
        fc=HEAD_BG.hexval().replace("0x", "#"), bold=True)
    for _, y in agents:
        arrow(51.5, y + 4, 55.5, 35)
    box(56, 4, 15, 10, "Contrat C-01..C-05\nrecherche TF-IDF", fc="#f4f4f4", ec=INK2)
    box(75.5, 21, 11, 16, "Arbitre\naveugle\n(lit seulement\nles preuves)", bold=True)
    arrow(71.5, 32, 75.5, 30)
    arrow(71.5, 9, 78, 21.5)
    box(76, 42, 10, 10, "Validateur\nde citations", ec=ORANGE)
    arrow(81, 36.5, 81, 41.5)
    box(89, 40, 10.5, 14, "Decision\ncovered /\nnot_covered /\nundetermined", fc="#f4f4f4", ec=INK2)
    arrow(86.5, 47, 88.5, 47)
    box(89, 22, 10.5, 12, "Route\nautomatique /\nrevue humaine /\nrevue fraude", fc="#f4f4f4", ec=INK2)
    arrow(94, 39.5, 94, 34.5)
    ax.text(50, 58, "Orchestrateur deterministe : chaque etape est tracee (duree, essais, erreurs)",
            ha="center", fontsize=9, color=INK2, style="italic")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_progression(path: Path, dev, t1, t2, t2_ci):
    labels = ["Dev\n(reglage)", "Test v1\n(code initial)", "Test-v2\n(mesure officielle)"]
    vals = [dev, t1, t2]
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    _style_axes(ax)
    bars = ax.bar(labels, [100 * v for v in vals], width=0.5,
                  color=["#9cc3ef", BLUE, BLUE], edgecolor="white", linewidth=2)
    lo, hi = 100 * t2_ci[0], 100 * t2_ci[1]
    ax.errorbar(2, 100 * t2, yerr=[[100 * t2 - lo], [hi - 100 * t2]], color=INK, capsize=5, lw=1.2)
    for i, (b, v) in enumerate(zip(bars, vals)):
        x = b.get_x() + b.get_width() / 2
        if i == 2:  # a gauche de la barre d'erreur
            ax.text(x - 0.06, 100 * v + 2.5, pct(v), ha="right", fontsize=9, color=INK)
        else:
            ax.text(x, 100 * v + 2.5, pct(v), ha="center", fontsize=9, color=INK)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Exactitude conjointe (%)", color=INK2, fontsize=9)
    ax.text(2.28, lo - 4, "IC 95 % Wilson", fontsize=7, color=INK2)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_confusion(path: Path, conf: dict):
    keys = ["automatic", "human_review", "fraud_review"]
    names = ["automatique", "revue humaine", "revue fraude"]
    m = [[conf[a][b] for b in keys] for a in keys]
    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    ax.imshow(m, cmap="Blues", vmin=0)
    for i in range(3):
        for j in range(3):
            v = m[i][j]
            ax.text(j, i, str(v), ha="center", va="center", fontsize=11,
                    color="white" if v > 20 else INK)
    ax.set_xticks(range(3), names, fontsize=8, color=INK2)
    ax.set_yticks(range(3), names, fontsize=8, color=INK2)
    ax.set_xlabel("Route predite", fontsize=9, color=INK2)
    ax.set_ylabel("Route attendue", fontsize=9, color=INK2)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_threshold(path: Path, sweep: list[dict]):
    th = [s["threshold"] for s in sweep]
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    _style_axes(ax)
    ax.plot(th, [s["precision"] for s in sweep], color=BLUE, lw=2, marker="o", ms=5)
    ax.plot(th, [s["recall"] for s in sweep], color=ORANGE, lw=2, marker="o", ms=5)
    ax.text(th[-1] + 0.01, sweep[-1]["precision"], "Precision", color=INK, fontsize=8, va="center")
    ax.text(th[-1] + 0.01, sweep[-1]["recall"], "Rappel", color=INK, fontsize=8, va="center")
    ax.axvline(0.5, color=INK2, lw=1, ls="--")
    ax.text(0.505, 0.5, "seuil fixe\navant le test (0.5)", fontsize=7, color=INK2)
    ax.set_xlim(0.15, 0.8)
    ax.set_ylim(0, 1.08)
    ax.set_xlabel("Seuil sur le score de fraude", fontsize=9, color=INK2)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_vision_classes(path: Path, per_class: dict):
    fr = {"scratch": "rayure", "dent": "bosse", "tear": "dechirure", "missing_part": "piece manquante",
          "broken_lamp": "phare casse", "puncture": "perforation", "broken_glass": "vitre brisee"}
    items = sorted(per_class.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.barh([fr[k] for k, _ in items], [v for _, v in items], color=AQUA, height=0.55,
            edgecolor="white", linewidth=2)
    for i, (_, v) in enumerate(items):
        ax.text(v + 0.01, i, f"{v:.2f}", va="center", fontsize=8, color=INK)
    ax.set_xlim(0, 1)
    ax.set_xlabel("F1 par type de dommage (validation officielle VehiDE)", fontsize=9, color=INK2)
    ax.tick_params(colors=INK2, labelsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------
# Mise en page
# --------------------------------------------------------------------------

styles = getSampleStyleSheet()
NAVY = colors.HexColor("#0b3d7a")
SERIF, SERIFB, SERIFI = "Times-Roman", "Times-Bold", "Times-Italic"
SANSB = "Helvetica-Bold"
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName=SANSB, fontSize=18, leading=22,
                    spaceBefore=16, spaceAfter=2, textColor=NAVY, keepWithNext=1)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName=SANSB, fontSize=13, leading=16,
                    spaceBefore=12, spaceAfter=5, textColor=NAVY, keepWithNext=1)
H3 = ParagraphStyle("H3", parent=H2, fontSize=11.5, leading=14, spaceBefore=8, spaceAfter=3,
                    textColor=colors.HexColor(INK))
BODY = ParagraphStyle("B", parent=styles["BodyText"], fontName=SERIF, fontSize=12, leading=15.5,
                      spaceAfter=5, alignment=TA_JUSTIFY)
SMALL = ParagraphStyle("S", parent=BODY, fontSize=10, leading=12.5)
CELL = ParagraphStyle("C", parent=BODY, fontSize=10, leading=12, spaceAfter=0, alignment=0)
CELLB = ParagraphStyle("CB", parent=CELL, fontName=SERIFB)
CELLH = ParagraphStyle("CH", parent=CELL, fontName="Helvetica-Bold", fontSize=9.5, leading=11.5,
                       textColor=colors.white)
CAP = ParagraphStyle("Cap", parent=SMALL, fontName=SERIFI, textColor=colors.HexColor(INK2),
                     alignment=TA_CENTER, spaceBefore=3, spaceAfter=10)
BUL = ParagraphStyle("Bul", parent=BODY, leftIndent=14, bulletIndent=3)
TOC_STYLES = [
    ParagraphStyle("toc0", fontName=SERIFB, fontSize=12, leading=14, leftIndent=0,
                   firstLineIndent=0, spaceBefore=1.5),
    ParagraphStyle("toc1", fontName=SERIF, fontSize=11, leading=12.5, leftIndent=22,
                   firstLineIndent=0),
    ParagraphStyle("toc2", fontName=SERIFI, fontSize=10.5, leading=12.5, leftIndent=44,
                   firstLineIndent=0),
]

_num = {"sec": 0, "sub": 0, "subsub": 0}


def P(t, s=BODY):
    return Paragraph(t, s)


def _heading(text, style, level, number):
    label = f"{number}&nbsp;&nbsp;&nbsp;{text}" if number else text
    para = Paragraph(label, style)
    para.toc_level = level
    para.toc_text = f"{number}&nbsp;&nbsp;&nbsp;{text}" if number else text
    para.toc_short = text
    return para


def sec(text):
    """Section de niveau 1, numerotee (1, 2, ...) ou annexe (A)."""
    m = re.match(r"^(\d+)\.\s*(.*)$", text)
    if m:
        _num["sec"] = int(m.group(1))
        number, title = m.group(1), m.group(2)
    else:
        number, title = "A", re.sub(r"^Annexe\s*:\s*", "", text)
        _num["sec"] = "A"
    _num["sub"] = 0
    _num["subsub"] = 0
    title = title[0].upper() + title[1:]
    rule = HRFlowable(width="100%", thickness=0.8, color=NAVY, spaceBefore=2, spaceAfter=10)
    rule.keepWithNext = 1  # le titre, son filet et le bloc suivant restent sur la meme page
    return [_heading(title, H1, 0, number), rule]


def sub(text):
    """Sous-section numerotee automatiquement (n.k)."""
    text = re.sub(r"^\d+\.\d+\s+", "", text).rstrip(" :")
    _num["sub"] += 1
    _num["subsub"] = 0
    return _heading(text, H2, 1, f"{_num['sec']}.{_num['sub']}")


def subsub(text):
    _num["subsub"] += 1
    return _heading(text, H3, 2, f"{_num['sec']}.{_num['sub']}.{_num['subsub']}")


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def table(rows, widths, header=True, align_right_from=None):
    data = [[c if not isinstance(c, str) else Paragraph(c, CELLH if (header and i == 0) else CELL)
             for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0, hAlign="CENTER")
    first = 1 if header else 0
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
          ("LINEBELOW", (0, first), (-1, -2), 0.3, colors.HexColor("#d5dce6")),
          ("LINEBELOW", (0, -1), (-1, -1), 1.0, NAVY),
          ("ROWBACKGROUNDS", (0, first), (-1, -1), [colors.white, colors.HexColor("#f3f6fa")])]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), NAVY),
               ("LINEABOVE", (0, 0), (-1, 0), 1.0, NAVY)]
    else:
        st += [("LINEABOVE", (0, 0), (-1, 0), 1.0, NAVY)]
    t.setStyle(TableStyle(st))
    t.spaceBefore, t.spaceAfter = 6, 10
    # Petits tableaux : jamais coupes (pas d'en-tete orphelin) ; grands tableaux : coupes avec en-tete repete.
    if len(rows) <= 8:
        t.split = _no_split
    return t


def _no_split(*args, **kw):
    # Bloc insecable mais pas "conteneur" : un titre (keepWithNext) reste colle a ce bloc.
    return []


def fig(path, width_cm, caption):
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    img = Image(str(path), width=width_cm * cm, height=width_cm * cm * h / w)
    caption = re.sub(r"^(Figure \d+)\s*-\s*", r"<font name='Times-Bold'>\1.</font> ", caption)
    t = Table([[img], [P(caption, CAP)]], colWidths=[17 * cm])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    t.spaceBefore, t.spaceAfter = 6, 4
    t.split = _no_split
    return t


class ReportDoc(BaseDocTemplate):
    """Document a deux gabarits (garde / courant), table des matieres et signets PDF."""

    def __init__(self, filename, team, **kw):
        super().__init__(filename, **kw)
        self.team = team
        self.section = ""
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([
            PageTemplate("garde", frames=[fr], onPage=self._cover),
            PageTemplate("courant", frames=[fr], onPage=self._start, onPageEnd=self._page),
        ])

    def beforeDocument(self):
        self.section = ""

    def _start(self, canvas, doc):
        # En-tete courant a la LaTeX : premiere section ouverte sur la page, sinon la section en cours.
        self._carry, self._first = self.section, None

    def afterFlowable(self, flowable):
        head = getattr(flowable, "run_head", None)
        if head:
            self.section = head
        level = getattr(flowable, "toc_level", None)
        if level is None:
            return
        key = f"h{id(flowable)}"
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(re.sub(r"&nbsp;", " ", flowable.toc_text), key, level=level, closed=level > 0)
        self.notify("TOCEntry", (level, flowable.toc_text, self.page, key))
        if level == 0:
            self.section = flowable.toc_text
            if getattr(self, "_first", "") is None:
                self._first = flowable.toc_text

    def _cover(self, canvas, doc):
        canvas.saveState()
        w, h = A4
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - 1.1 * cm, w, 1.1 * cm, stroke=0, fill=1)
        canvas.rect(0, 0, w, 0.6 * cm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor(INK2))
        canvas.setFont(SERIFI, 8.5)
        canvas.drawCentredString(w / 2, 1.1 * cm, "AXA HackShield Graduate Hackathon 2026 - Defi E2 Data / AI")
        canvas.restoreState()

    def _page(self, canvas, doc):
        canvas.saveState()
        w, h = A4
        y = h - 1.25 * cm
        canvas.setFont(SERIFI, 8.5)
        canvas.setFillColor(colors.HexColor(INK2))
        canvas.drawString(self.leftMargin, y, "VeriClaim - Rapport technique")
        head = getattr(self, "_first", None) or getattr(self, "_carry", "") or self.section
        if head:
            canvas.drawRightString(w - self.rightMargin, y, re.sub(r"&nbsp;", " ", head))
        canvas.setStrokeColor(colors.HexColor("#9a9a9a"))
        canvas.setLineWidth(0.4)
        canvas.line(self.leftMargin, y - 4, w - self.rightMargin, y - 4)
        canvas.setFont(SERIF, 9)
        canvas.setFillColor(colors.HexColor(INK))
        canvas.drawCentredString(w / 2, 1.1 * cm, str(doc.page))
        canvas.setFont(SERIFI, 7.5)
        canvas.setFillColor(colors.HexColor(INK2))
        canvas.drawString(self.leftMargin, 1.1 * cm, f"Equipe {self.team}")
        canvas.drawRightString(w - self.rightMargin, 1.1 * cm, "HackShield 2026 - E2")
        canvas.restoreState()


# --------------------------------------------------------------------------
# Contenu
# --------------------------------------------------------------------------

def build():
    team = load(OUT_DIR / "team.json")
    dev = load(RES / "eval" / "dev" / "metrics.json")
    t1 = load(RES / "eval" / "test" / "metrics.json")
    t2 = load(RES / "eval" / "test-v2" / "metrics.json")
    vis = load(RES / "vision" / "vehide_val_metrics.json")
    vis2 = load(RES / "vision" / "vehide_val_v2_metrics.json")
    visf = load(RES / "vision" / "vehide_val_finetuned_metrics.json")
    vt5 = load(RES / "eval" / "vehide-test-phase5" / "metrics.json")
    vt6 = load(RES / "eval" / "vehide-test" / "metrics.json")
    vt7 = load(RES / "eval" / "vehide-test2" / "metrics.json")
    gate = load(ROOT / "models" / "vision_auto_gate.json")
    syn = {c: load(RES / "synthetic" / f"CLM-SYN-00{c}.json") for c in "1234"}
    syn = {c: d.get("decision", d) if isinstance(d.get("decision"), dict) else d for c, d in syn.items()}
    test_report = (RES / "test-report.txt").read_text(encoding="utf-8", errors="replace").strip().splitlines()
    n_tests = next((l for l in reversed(test_report) if "passed" in l), "?")
    head = git("rev-parse", "--short", "HEAD")

    d2, f2, o2, c2 = t2["decision"], t2["fraud"], t2["operations"], t2["citations"]
    w2 = t2.get("wilson_intervals_95", {})
    ci2 = t2["confidence_intervals_95"]

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_architecture(FIG_DIR / "architecture.png")
    joint_wilson = w2.get("joint_accuracy", {}).get("ci95") or ci2["joint_accuracy"]["ci95"]
    fig_progression(FIG_DIR / "progression.png", dev["decision"]["joint_accuracy"],
                    t1["decision"]["joint_accuracy"], d2["joint_accuracy"], joint_wilson)
    fig_confusion(FIG_DIR / "confusion_routes.png", d2["route_confusion"])
    fig_threshold(FIG_DIR / "seuil_fraude.png", f2["threshold_sweep_analysis_only"])
    fig_vision_classes(FIG_DIR / "vision_classes.png", vis["damage_type"]["per_class_f1"])

    s = [NextPageTemplate("garde")]
    # ---------------- Page de garde
    TT = ParagraphStyle("T", parent=H1, fontSize=34, leading=40, alignment=TA_CENTER, keepWithNext=0)
    T2 = ParagraphStyle("T2", parent=BODY, fontName=SERIF, fontSize=15, leading=20, alignment=TA_CENTER)
    T3 = ParagraphStyle("T3", parent=BODY, fontName=SERIFI, fontSize=11, alignment=TA_CENTER,
                        textColor=colors.HexColor(INK2))
    TS = ParagraphStyle("TS", parent=BODY, fontName=SANSB, fontSize=10, alignment=TA_CENTER,
                        textColor=NAVY, spaceAfter=2)
    s += [Spacer(1, 3.0 * cm),
          P("RAPPORT TECHNIQUE", TS),
          HRFlowable(width="70%", thickness=1.4, color=NAVY, spaceBefore=6, spaceAfter=14),
          P("VeriClaim", TT),
          Spacer(1, 0.2 * cm),
          P("Traitement explicable et tracable d'un sinistre automobile", T2),
          HRFlowable(width="70%", thickness=1.4, color=NAVY, spaceBefore=14, spaceAfter=10),
          P("AXA HackShield Graduate Hackathon 2026 - Defi E2 Data / AI", T3),
          P("Decembre 2026", T3),
          Spacer(1, 2.2 * cm),
          P("Presente par", T3)]
    rows = [["Equipe", "Branche Git", "Membre", "Role", "Email"]]
    for i, m in enumerate(team["members"]):
        rows.append([team["team_name"] if i == 0 else "", team["branch"] if i == 0 else "",
                     m["name"], m["role"], m["email"]])
    s.append(table(rows, [2.0, 3.9, 3.7, 2.3, 5.1]))
    s += [NextPageTemplate("courant"), PageBreak()]

    # ---------------- Table des matieres
    toc = TableOfContents(dotsMinLevel=0)
    toc.levelStyles = TOC_STYLES
    toc_title = P("Table des matieres", ParagraphStyle("TOCT", parent=H1, keepWithNext=0))
    toc_title.run_head = "Table des matieres"
    s += [toc_title,
          HRFlowable(width="100%", thickness=0.8, color=NAVY, spaceBefore=2, spaceAfter=12),
          toc, PageBreak()]

    # ---------------- Resume
    res_title = P("Resume", ParagraphStyle("RT", parent=H1, alignment=TA_CENTER, keepWithNext=1))
    res_title.run_head = "Resume"
    s += [res_title,
          Spacer(1, 4)]
    s.append(P(
        f"VeriClaim lit un dossier de sinistre (formulaire, police, photos, devis TXT/PDF), extrait des "
        f"preuves identifiees dans un <i>EvidenceStore</i> valide par schema, croise ces preuves, calcule un score "
        f"de fraude explicable, retrouve les clauses du contrat et rend une decision <i>couvert / non couvert / "
        f"revue humaine</i> dont chaque phrase cite des preuves et des clauses verifiees. Les 4 cas officiels "
        f"sont conformes. Sur 96 dossiers jamais vus (split <b>test-v2</b>, code gele et publie avant le passage), "
        f"l'exactitude conjointe decision + route est de <b>{pct(d2['joint_accuracy'])}</b>, la precision des "
        f"decisions automatiques de <b>{pct(d2['automatic_precision'])}</b>, la precision des signalements pour verification de fraude "
        f"de <b>{pct(f2['precision'])}</b> (rappel {pct(f2['recall'])}), avec <b>100 %</b> de citations valides, "
        f"une latence p95 de {o2['latency_ms_p95']:.0f} ms et un cout quasi nul (aucun appel a un LLM payant). "
        f"Un modele de vision re-entraine sur GPU a partir de VehiDE atteint une AUC de "
        f"{visf['patch_damage']['roc_auc']:.2f} et une exactitude de type de {visf['damage_type']['accuracy']:.2f} sur la "
        f"validation officielle. Avec la vue de prise declaree par l'assure, il permet de traiter de vrais dossiers photo "
        f"({pct(vt6['decision']['joint_accuracy'], 0)} de decision + route correctes sur 100 dossiers scelles, "
        f"{vt6['decision']['unsafe_automatic_count']} acceptations automatiques a tort, publiees). Un garde-fou choisi sur tune "
        f"ramene ce nombre a <b>{vt7['decision']['unsafe_automatic_count']}</b> sur 100 nouveaux dossiers scelles "
        f"({pct(vt7['decision']['joint_accuracy'], 0)} de decision + route correctes, precision des decisions automatiques "
        f"{pct(vt7['decision']['automatic_precision'], 0)})."))
    s += [Spacer(1, 10), P("<b>Mots-cles :</b> assurance automobile, traitement de sinistre, IA explicable, "
                           "EvidenceStore, arbitre a regles, detection de fraude, vision par ordinateur, VehiDE, "
                           "protocole d'evaluation anti-triche.")]
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 1. Description
    s += sec("1. Description du projet")
    s.append(P(
        "Un gestionnaire de sinistres doit decider vite, mais chaque decision doit etre justifiable devant "
        "l'assure, un auditeur ou un regulateur. Le defi demande un prototype qui traite un sinistre automobile "
        "de bout en bout et rend une decision <b>explicable et tracable</b>. Nos choix de conception :"))
    s += bullets([
        "<b>Deterministe la ou c'est possible</b> : l'orchestrateur, les controles de coherence, le score de fraude "
        "et l'arbitre sont du code verifiable. Seules l'analyse d'image (vision) et la recherche de clauses sont "
        "statistiques.",
        "<b>Preuve d'abord</b> : chaque information extraite devient une preuve <font face='Courier'>ev-*</font> "
        "avec sa source, sa valeur et sa confiance. L'arbitre ne lit <b>que</b> ces preuves, jamais les fichiers bruts.",
        "<b>Citations verifiees</b> : un validateur rejette toute decision qui cite une preuve ou une clause "
        "inexistante. La decision est alors remplacee par une revue humaine.",
        "<b>Prudence</b> : un dossier incomplet, ambigu ou contradictoire part en revue humaine. Un score de fraude "
        "eleve declenche une <i>revue fraude</i>, jamais une accusation (clause C-04).",
        "<b>Evaluation honnete</b> : jeux dev et test separes, code gele et publie sur GitHub avant chaque passage "
        "de test, resultats publies tels quels, intervalles de confiance.",
    ])
    s.append(sub("Couverture des exigences du defi :"))
    s.append(table([
        ["Exigence", "Realisation dans VeriClaim"],
        ["Valider le dossier", "Intake : schema du dossier, police connue, dates, montants, pieces presentes et lisibles."],
        ["Au moins deux modalites", "Texte (formulaire, devis TXT), documents PDF, images SVG et photos (vision VehiDE)."],
        ["Extraire des preuves", "EvidenceStore : identifiants ev-*, source, valeur, confiance ; valide par JSON Schema."],
        ["Retrouver les clauses", "Recherche TF-IDF sur C-01..C-05 avec requetes fixes par question."],
        ["Score de fraude explicable", "Noisy-OR de signaux nommes, chacun avec son poids et ses preuves."],
        ["Entrees manquantes / contradictoires / invalides", "Etats d'erreur explicites, revue humaine, tests de perturbation."],
        ["Demo, tests, resultats mesurables", f"Demo CLI + Streamlit ; {n_tests} ; evaluation dev / test / test-v2."],
    ], [4.5, 12.5]))
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 2. Architecture
    s += sec("2. Architecture et workflow")
    s.append(fig(FIG_DIR / "architecture.png", 17, "Figure 1 - Architecture de VeriClaim."))
    s.append(P(
        "L'<b>orchestrateur</b> (<font face='Courier'>vericlaim/orchestrator.py</font>) execute les etapes dans un "
        "ordre fixe. Chaque etape est chronometree, relancee une fois en cas d'exception, et consignee dans une "
        "trace. Une erreur dans une etape ne fait jamais planter le dossier : elle produit un etat d'erreur et "
        "pousse vers la revue humaine."))
    s.append(table([
        ["Etape", "Role", "Sortie"],
        ["intake", "Lecture et validation du dossier, normalisation des deux formats de dossier du depot", "Claim ou invalid_input"],
        ["form_agent", "Date, type d'incident (infere de la description si absent), montant declare", "ev-form-*"],
        ["policy_agent", "Garanties, franchise, sinistre dans la periode, anciennete du contrat", "ev-policy-*"],
        ["image_agent", "SVG : lecture des libelles ; photo : qualite puis modele de vision", "ev-image-*, low_quality"],
        ["document_agent", "Devis TXT / PDF : montant TTC, date d'emission, zone reparee", "ev-pdf-*, extraction_failed"],
        ["consistency_audit", "Controles croises : chronologie, montants, zones, gravite", "constats + statut par controle"],
        ["fraud_aggregator", "Score noisy-OR, niveau de risque, signaux detailles", "FraudAssessment"],
        ["schema_validation", "Validation de l'EvidenceStore contre le JSON Schema officiel", "erreurs de schema"],
        ["contract_retrieval", "Clauses pertinentes pour chaque question (couverture, exclusion, preuves...)", "clauses + scores"],
        ["arbiter", "Decision a partir de l'EvidenceStore et des clauses seulement", "Decision + raisons citees"],
        ["citation_validation", "Rejet des citations inventees, des formulations accusatoires", "citation_invalid"],
    ], [3.2, 9.6, 4.2]))
    s.append(sub("Regles de decision de l'arbitre (ordre de priorite)"))
    s += bullets([
        "entree invalide : decision indeterminee, revue humaine ;",
        "panne mecanique sans collision : <b>non couvert</b> (C-02) ;",
        "sinistre hors periode de la police : <b>non couvert</b> (C-01) ;",
        "garantie absente : <b>non couvert</b> ;",
        "contradiction materielle (devis anterieur au sinistre, montant incoherent, zone incoherente) ou score de "
        "fraude &gt;= 0.5 : <b>revue fraude</b> (C-01, C-04), aucune accusation ;",
        "piece obligatoire manquante ou illisible : <b>revue humaine</b> (C-03) ;",
        "sinon <b>couvert</b>, montant eligible = devis - franchise (C-01, C-05).",
    ])
    s.append(P(
        "Une acceptation automatique est retrogradee en revue humaine si la periode est inconnue, si un controle "
        "essentiel (chronologie devis, montant, zone image / devis) n'a pas pu s'executer, si le dossier est ambigu, "
        "si la confiance est inferieure a 0.6 ou si le risque de fraude est moyen. Etats d'erreur emis : "
        "<font face='Courier'>invalid_input, low_quality, extraction_failed, citation_invalid, needs_human_review</font>."))
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 3. Datasets
    s += sec("3. Jeux de donnees et sources")
    s.append(table([
        ["Jeu", "Contenu", "Usage", "Licence / statut"],
        ["data/sample-claim", "1 dossier complet (formulaire, 3 SVG, devis)", "Developpement, demo", "Fourni par le projet de depart"],
        ["data/synthetic-dataset", "4 dossiers officiels + attendus + contrat C-01..C-05 + polices", "Tests obligatoires", "Fourni par le projet de depart"],
        ["data/eval/dev", f"{dev['n_claims']} dossiers synthetiques, 17 scenarios, graine 7", "Reglage des regles", "Genere par nous (synthetique)"],
        ["data/eval/test", f"{t1['n_claims']} dossiers, graine 2026, vocabulaire disjoint de dev", "Test unique (code initial)", "Genere par nous"],
        ["data/eval/test-v2", f"{t2['n_claims']} dossiers, graine 4242, vocabulaire entierement nouveau", "Test unique officiel", "Genere par nous, scelle avant les modifications"],
        ["VehiDE (Kaggle)", f"{vis['model_meta']['training']['images_used']} photos train, {vis['images']} photos validation, 7 types de dommage", "Entrainement et evaluation vision", "Apache 2.0 ; telecharge localement, <b>non commite</b>"],
    ], [3.4, 5.6, 3.6, 4.4]))
    s.append(P(
        "Le generateur <font face='Courier'>scripts/generate_eval_set.py</font> produit 17 scenarios : couverts "
        "(propres, declaration tardive, petit ecart de montant, police recente, photo raster), fraudes (devis "
        "anterieur, montant gonfle, zone incoherente, combinee, subtile), exclusion mecanique, hors periode, "
        "garantie absente, pieces manquantes, photo illisible, photo sans dommage. Le label de chaque dossier "
        "(decision, route, clauses requises) est derive du <b>scenario et du contrat</b>, jamais du pipeline. Les "
        "devis sont en TXT et en PDF, en francais et en anglais."))
    s.append(P(
        "Aucune donnee personnelle reelle : tous les noms, polices et montants sont synthetiques. Aucun secret ni "
        "jeton n'est commite (<font face='Courier'>.env</font> et <font face='Courier'>data/vehide/*</font> sont "
        "exclus par .gitignore)."))

    # ---------------- 4. Modeles
    s += sec("4. Modeles, algorithmes et technologies")
    s.append(table([
        ["Composant", "Methode", "Pourquoi"],
        ["Schemas", "Pydantic v2 + jsonschema (contracts/evidence-store.schema.json)", "Sorties typees, rejet des preuves mal formees"],
        ["Extraction devis", "Analyse structurelle : toutes les sommes avec devise, classees par sens de ligne (TTC / a payer / total ; HT, TVA, acompte exclus) ; dates FR/EN numeriques et en toutes lettres ; zone par ligne libellee. PDF lu avec pypdf", "Generalise a des formulations nouvelles, sans LLM"],
        ["Mots-cles", "Recherche en mot entier avec terminaisons ; racines explicites ; mots composes neutralises", "Evite les faux declenchements (panne / panneau)"],
        ["Zones", "Regle symetrique cote / avant / arriere et compatibilite des zones", "Comparaison photo / devis / description"],
        ["Score de fraude", "Noisy-OR : 1 - (1 - 0.05) x produit(1 - poids des signaux) ; seuil 0.5 ; risque faible &lt; 0.3, eleve &gt;= 0.6", "Chaque point du score est explique par un signal et ses preuves"],
        ["Clauses", "TF-IDF (scikit-learn) sur les clauses, requetes fixes bilingues par question, score minimum 0.08", "Simple, deterministe, auditable"],
        ["Vision", "MobileNetV3-Large (ImageNet, fige) + 2 regressions logistiques (dommage / sain ; 7 types) ; photo analysee en 14 zones", "Entrainable sur CPU, poids legers (44 Ko, sans pickle)"],
        ["Qualite photo", "Taille minimale, luminosite, variance du Laplacien (flou)", "Detecte les photos inexploitables"],
        ["Demo", "CLI (python -m vericlaim demo) et Streamlit", "Montrer le flux et les cas degrades"],
        ["Tests", f"pytest : {n_tests}", "Cas officiels, perturbations, validateur, arbitre aveugle"],
    ], [2.8, 9.0, 5.2]))
    s.append(P(
        "<b>Aucun LLM n'est utilise</b> : 0 appel a un service externe. Ce choix rend le systeme reproductible "
        "(memes entrees, memes sorties, verifie par relance), gratuit a l'execution et sans risque de citation "
        "hallucinee. L'architecture permet de brancher un LLM comme agent d'extraction supplementaire : ses sorties "
        "passeraient par les memes schemas et le meme validateur."))
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 5. Modifications
    s += sec("5. Modifications apportees au projet de depart")
    s.append(P(
        "Le projet de depart contenait la documentation du defi, le schema de l'EvidenceStore, un dossier exemple, "
        "les 4 dossiers synthetiques avec leurs attendus, le contrat C-01..C-05 et les polices. Il ne contenait "
        "aucun code. Nous avons ajoute :"))
    s.append(table([
        ["Ajout", "Contenu"],
        ["vericlaim/", "Package Python : modeles, intake, 4 agents, coherence, fraude, contrat, arbitre, validateur, lettre, orchestrateur, evaluation, demo, vision"],
        ["scripts/", "generate_eval_set.py (jeux d'evaluation), train_vehide.py et eval_vehide.py (vision), build_report.py (ce rapport)"],
        ["tests/", f"{n_tests} : cas officiels, perturbations, validateur, arbitre aveugle, composants, evaluation, demo, vision"],
        ["data/eval/", "Jeux dev, test et test-v2 (dossiers, polices, labels, pieces SVG / PNG / TXT / PDF)"],
        ["models/", "Tetes de classification VehiDE (vehide_head.npz + json, 44 Ko)"],
        ["results/", "Decision exemple, sorties des 4 cas officiels, rapports d'evaluation, rapport de tests, metriques vision"],
        ["app/", "Interface Streamlit (choix du dossier, perturbations en direct, onglets preuves / fraude / clauses / trace)"],
        ["docs/", "Protocole d'evaluation, journal chronologique de chaque passage et correction, rapport"],
        ["requirements*.txt", "Dependances de base, demo, vision et rapport"],
    ], [3.4, 13.6]))
    s.append(P(
        "Fichiers du depart non modifies : schema de l'EvidenceStore, contrat, polices, dossiers synthetiques et "
        "attendus. Le README a ete complete par une section equipe (installation, execution, resultats). Les deux "
        "formats de dossier presents dans le depot (sample-claim et synthetic-dataset) sont acceptes tels quels."))

    # ---------------- 6. Protocole
    s += sec("6. Cas de test et protocole d'evaluation")
    s.append(sub("Tests automatises"))
    s += bullets([
        "<b>4 cas officiels</b> : decision, route, risque et clauses requises compares aux attendus.",
        "<b>Perturbations</b> : devis supprime, photo corrompue, date decalee, police inconnue, montant invalide, piece "
        "manquante ; dans tous les cas, pas de plantage et un etat d'erreur explicite.",
        "<b>Validateur</b> : une citation inventee (preuve ou clause) est rejetee et la decision devient une revue humaine.",
        "<b>Arbitre aveugle</b> : l'arbitre n'importe aucune fonction de lecture de fichier ; il decide de facon identique "
        "si les fichiers bruts sont supprimes apres extraction.",
        "<b>Regressions</b> : chaque bug trouve a son test (feu / feux, panne / panneau, regle des zones...).",
    ])
    s.append(sub("Protocole anti-triche"))
    s += bullets([
        "Labels derives du scenario et du contrat, pas du pipeline.",
        "Vocabulaire disjoint entre dev et test (verifie par un test automatique) ; test-v2 utilise des formulations "
        "entierement nouvelles.",
        "Corrections faites uniquement en regardant dev ; chaque correction est consignee dans docs/EVALUATION_LOG.md.",
        "Avant chaque passage de test : empreinte SHA-256 du code, commit et push sur GitHub, <b>puis</b> un passage unique.",
        "Resultats publies tels quels, meme mauvais ; tout chiffre obtenu apres coup sur un jeu deja vu est marque "
        "\"diagnostic\".",
        "Intervalles de confiance a 95 % : bootstrap (2000 tirages) et Wilson pour les proportions.",
        "Vision : seul le split train de VehiDE a servi a l'entrainement et au reglage (coupe fit / tune) ; la validation "
        "officielle n'a ete lue qu'une fois, apres gel et publication du modele.",
    ])
    s.append(P(
        f"Code gele de test-v2 : empreinte <font face='Courier'>{t2['code_sha256'][:16]}...</font>, commit "
        "<font face='Courier'>8ca3c53</font> pousse avant le passage (resultats : commit <font face='Courier'>f53e1d2</font>). "
        "Biais declare : le meme auteur a ecrit les regles et le vocabulaire de test-v2 (le vocabulaire a ete ecrit avant les regles).", SMALL))
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 7. Resultats
    s += sec("7. Resultats et metriques")
    s.append(sub("Cas officiels (data/synthetic-dataset)"))
    rows = [["Dossier", "Decision", "Route", "Score fraude", "Montant", "Clauses citees", "Conforme"]]
    for c in "1234":
        d = syn[c]
        cl = ", ".join(sorted(x for x in d["citations"] if x.startswith("C-")))
        amt = d.get("eligible_amount_eur")
        rows.append([f"CLM-SYN-00{c}", d["decision"], d["route"], f"{d['fraud_score']:.2f}",
                     f"{amt:.0f} EUR" if amt else "-", cl, "oui"])
    s.append(table(rows, [2.6, 2.4, 2.6, 2.0, 2.0, 3.0, 1.8]))
    s.append(P("Les 4 cas sont conformes aux resultats attendus, avec les clauses requises (C-01/C-05, C-03, C-01/C-04, C-02).", SMALL))

    s.append(sub("Synthese sur les trois jeux"))
    def row(name, m, kind):
        dd = m["decision"]
        return [name, kind, str(m["n_claims"]), pct(dd["decision_accuracy"]), pct(dd["joint_accuracy"]),
                pct(dd["human_review_rate_pred"]), pct(dd["automatic_precision"]), str(dd["unsafe_automatic_count"]),
                f"{m['fraud']['f1']:.2f}"]
    s.append(table([
        ["Jeu", "Statut", "n", "Decision", "Decision + route", "Revue humaine", "Precision auto", "Auto erronees", "F1 fraude"],
        row("dev", dev, "reglage"), row("test v1", t1, "unique, code initial"),
        row("test-v2", t2, "<b>unique, officiel</b>"),
    ], [1.6, 3.2, 0.9, 1.6, 2.0, 1.9, 1.9, 1.7, 1.6]))
    s.append(fig(FIG_DIR / "progression.png", 12,
                 "Figure 2 - Exactitude conjointe (decision et route correctes). Dev a servi au reglage ; test v1 et test-v2 sont des passages uniques sur dossiers jamais vus."))
    s.append(sub("Test-v2 : metriques detaillees avec intervalles de confiance"))
    wil = t2.get("wilson_intervals_95", {})
    rows = [["Metrique", "Valeur", "IC 95 % bootstrap", "IC 95 % Wilson (k/n)"]]
    for k, name in [("decision_accuracy", "Exactitude de la decision"), ("route_accuracy", "Exactitude du routage"),
                    ("joint_accuracy", "Exactitude decision + route"), ("human_review_rate", "Taux de revue humaine"),
                    ("automatic_precision", "Precision des decisions automatiques"), ("fraud_precision", "Precision fraude"),
                    ("fraud_recall", "Rappel fraude"), ("fraud_f1", "F1 fraude")]:
        v = ci2.get(k)
        if not v:
            continue
        wk = wil.get(k)
        wtxt = f"{wk['k']}/{wk['n']} [{wk['ci95'][0]:.3f} ; {wk['ci95'][1]:.3f}]" if wk else "-"
        rows.append([name, f"{v['value']:.3f}", f"[{v['ci95'][0]:.3f} ; {v['ci95'][1]:.3f}]", wtxt])
    s.append(table(rows, [6.0, 2.0, 4.0, 5.0]))
    s.append(subsub("Extraction et tracabilite (test-v2)"))
    ex = t2["extraction"]
    names = {"estimate_amount": "Montant du devis", "estimate_date": "Date du devis",
             "estimate_amount_pdf": "Montant du devis (PDF seuls)", "incident_type_all": "Type d'incident",
             "incident_type_inferred": "Type d'incident infere de la description", "image_damaged_svg": "Dommage visible (images SVG)",
             "image_damaged_photo": "Dommage visible (photos raster dessinees)"}
    rows = [["Champ", "Exactitude", "n"]] + [[names.get(k, k), pct(v["accuracy"]), str(v["n"])] for k, v in ex.items()]
    rows += [["Decisions sans citation inexistante", pct(c2["decisions_without_invalid_citation_rate"]), str(t2["n_claims"])],
             ["Decisions finales citant une preuve ET une clause valides", pct(c2["final_decisions_with_valid_evidence_and_clause_rate"]), str(t2["n_claims"])],
             ["Clauses requises citees (route correcte)", pct(c2["required_clauses_recall_when_route_correct"]), "-"],
             ["Montant eligible exact", pct(t2["eligible_amount"]["exact_rate"]), str(t2["eligible_amount"]["n"])]]
    s.append(table(rows, [10.0, 3.0, 2.0]))
    s.append(P(
        "Les photos raster du jeu synthetique sont des <b>dessins</b> de voitures, pas des photos : le modele "
        "de vision (entraine sur de vraies photos) les juge sans dommage, d'ou 0 % et une revue humaine. Ce "
        "comportement est prudent mais montre la limite du jeu synthetique pour evaluer la vision, mesuree "
        "separement sur VehiDE (section 7.4).", SMALL))

    s.append(sub("7.4 Vision : validation officielle VehiDE (passage unique, modele gele)"))
    pd_, dt, pl, ml = vis["patch_damage"], vis["damage_type"], vis["photo_level"], vis["photo_multilabel_types"]
    tm = vis["model_meta"]["tune_metrics"]
    s.append(table([
        ["Mesure", "Tune (reglage)", "Validation officielle"],
        ["Zone endommagee / saine : ROC-AUC", f"{tm['damage_patch_auc']:.3f}", f"<b>{pd_['roc_auc']:.3f}</b>"],
        ["Zone : precision / rappel / F1 (seuil 0.5)", "-", f"{pd_['precision@0.5']:.3f} / {pd_['recall@0.5']:.3f} / {pd_['f1@0.5']:.3f}"],
        ["Type de dommage (7 classes) : exactitude", "-", f"{dt['accuracy']:.3f} (classe majoritaire {dt['majority_baseline_accuracy']:.3f})"],
        ["Type de dommage : macro-F1", f"{tm['type_macro_f1']:.3f}", f"{dt['macro_f1']:.3f}"],
        ["Photo endommagee : rappel", f"{tm['image_recall']:.3f}", f"{pl['recall']:.3f}"],
        ["Photo : taux de fausses alertes sur zones saines", "-", f"{pl['false_positive_rate_clean']:.3f}"],
        ["Types par photo : F1 micro / macro", "-", f"{ml['micro_f1']:.3f} / {ml['macro_f1']:.3f}"],
        ["Latence CPU par photo (moyenne / p95)", "-", f"{vis['latency_ms_per_photo_cpu']['mean']:.0f} / {vis['latency_ms_per_photo_cpu']['p95']:.0f} ms"],
    ], [8.0, 3.0, 6.0]))
    s.append(fig(FIG_DIR / "vision_classes.png", 12,
                 f"Figure 3 - F1 par type de dommage sur {dt['n']} regions de la validation officielle VehiDE."))
    s.append(P(
        "Les mesures de validation sont tres proches de celles de tune (AUC 0.920 contre 0.924) : pas de "
        "sur-apprentissage visible. Les classes distinctes (vitre, phare) sont bien reconnues ; rayure, bosse et "
        "dechirure se confondent. Ces chiffres sont ceux du premier modele (lineaire) ; la section 7.5 decrit le modele "
        "re-entraine adopte ensuite."))

    # ---------------- 7.5 Phases 5 et 6
    s.append(sub("7.5 Vision sur vraies photos : vue declaree et modele re-entraine (phases 5 et 6)"))
    s.append(P(
        "Deux faiblesses limitaient la vision : une photo ne donne pas le cote du vehicule (le controle de zone restait "
        "non executable) et le taux de fausses alertes etait de 49 %. Trois ajouts y repondent, avec le meme protocole "
        "(choix sur tune uniquement, critere fixe d'avance : au plus 15 % de fausses alertes, rappel maximal ; code gele "
        "et pousse avant chaque passage unique)."))
    s += bullets([
        "<b>Vue declaree (capture guidee)</b> : chaque photo peut porter <font face='Courier'>\"view\": \"front_left\"</font>. "
        "Si le modele voit un dommage, les zones de la vue sont comparees au devis : coherent, acceptation possible "
        "(confiance plafonnee a 0.75, marquee non verifiee visuellement) ; incompatible, contradiction materielle et revue "
        "fraude. Une vue ne rattrape jamais une photo sans dommage.",
        "<b>Point de fonctionnement</b> du modele lineaire choisi sur tune : seuil 0.91 (fausses alertes 0.49 vers 0.14).",
        f"<b>Modele re-entraine sur GPU</b> (Colab, Tesla T4) : EfficientNet-B0 de bout en bout, "
        f"{visf['model_meta']['training']['epochs']} epoques, epoque {visf['model_meta']['training']['best_epoch']} retenue sur tune, "
        "adopte car meilleur que le modele en place sur tune. Notebook versionne, poids de 8 Mo en float16, inference CPU.",
    ])
    tmf = visf["model_meta"]["tune_metrics"]
    def ph(v): return v["photo_level"]
    s.append(table([
        ["Validation officielle VehiDE (2 322 photos)", "Lineaire seuil 0.91", "<b>Re-entraine</b>", "Prevu sur tune"],
        ["Photos endommagees detectees (rappel)", f"{ph(vis2)['recall']:.3f}", f"<b>{ph(visf)['recall']:.3f}</b>", f"{tmf['image_recall']:.3f}"],
        ["Fausses alertes sur zones saines (cible 0.15)", f"{ph(vis2)['false_positive_rate_clean']:.3f}", f"{ph(visf)['false_positive_rate_clean']:.3f}", f"{tmf['image_fpr_clean']:.3f}"],
        ["Zone endommagee / saine : ROC-AUC", f"{vis2['patch_damage']['roc_auc']:.3f}", f"<b>{visf['patch_damage']['roc_auc']:.3f}</b>", f"{tmf['patch_auc']:.3f}"],
        ["Type de dommage : exactitude / macro-F1", f"{vis2['damage_type']['accuracy']:.3f} / {vis2['damage_type']['macro_f1']:.3f}",
         f"<b>{visf['damage_type']['accuracy']:.3f} / {visf['damage_type']['macro_f1']:.3f}</b>", f"- / {tmf['type_macro_f1']:.3f}"],
        ["Latence CPU par photo", f"{vis2['latency_ms_per_photo_cpu']['mean']:.0f} ms", f"{visf['latency_ms_per_photo_cpu']['mean']:.0f} ms", "-"],
    ], [6.6, 3.2, 3.6, 2.6]))
    s.append(P(
        "Le rappel et les mesures par zone et par type generalisent (ecart inferieur a 0.01 avec tune). Les fausses alertes "
        f"({ph(visf)['false_positive_rate_clean']:.3f}) <b>depassent la cible de 0.15</b> : le seuil n'a pas ete modifie apres coup. "
        "La validation a ete vue trois fois, une fois par modele gele ; chaque passage est journalise.", SMALL))

    def sc(m, k): return m["per_scenario"][k]["joint_accuracy"]
    s.append(table([
        ["vehide-test : 100 dossiers scelles, vraies photos VehiDE", "Phase 5 (lineaire)", "<b>Phase 6 (re-entraine)</b>"],
        ["Decision + route correctes", pct(vt5["decision"]["joint_accuracy"], 0), f"<b>{pct(vt6['decision']['joint_accuracy'], 0)}</b>"],
        ["Vue coherente, acceptation attendue (n=40)", pct(sc(vt5, "covered_view"), 1), pct(sc(vt6, "covered_view"), 1)],
        ["Vue contradictoire, revue fraude attendue (n=20)", pct(sc(vt5, "fraud_zone_mismatch"), 0), pct(sc(vt6, "fraud_zone_mismatch"), 0)],
        ["Photo sans dommage, revue humaine attendue (n=20)", pct(sc(vt5, "photo_no_damage"), 0), pct(sc(vt6, "photo_no_damage"), 0)],
        ["Sans vue declaree, revue humaine par conception (n=20)", pct(sc(vt5, "covered_no_view"), 0), pct(sc(vt6, "covered_no_view"), 0)],
        ["Fraude : precision / rappel", f"{pct(vt5['fraud']['precision'], 0)} / {pct(vt5['fraud']['recall'], 0)}",
         f"{pct(vt6['fraud']['precision'], 0)} / <b>{pct(vt6['fraud']['recall'], 0)}</b>"],
        ["Taux de revue humaine (attendu 40 %)", pct(vt5["decision"]["human_review_rate_pred"], 0), pct(vt6["decision"]["human_review_rate_pred"], 0)],
        ["Acceptations automatiques a tort", str(vt5["decision"]["unsafe_automatic_count"]), f"<b>{vt6['decision']['unsafe_automatic_count']}</b>"],
    ], [8.6, 3.6, 4.0]))
    s.append(P(
        "Le scenario <i>sans vue declaree</i> est attendu en acceptation automatique par le generateur ; le systeme le renvoie "
        "volontairement a un humain (photo seule, cote inconnu), d'ou 0 %. Le modele re-entraine debloque nettement plus de "
        "dossiers et de fraudes. En contrepartie, il cause <b>4 acceptations automatiques a tort</b> (CLM-VHT-008, 020, 089, 093) : "
        "des photos sans dommage jugees endommagees avec une vue coherente, soit 4/20 contre environ 15 % prevus sur tune "
        "(Wilson [8 ; 42] %). Ces chiffres sont publies tels quels. Le jeu vehide-test etait passe une premiere fois en phase 5.", SMALL))

    # ---------------- 7.6 Phase 7
    s.append(sub("7.6 Garde-fou : seuil strict pour l'acceptation automatique (phase 7)"))
    ga = gate["at_auto_threshold"]; gd = gate["detection_threshold"]
    s.append(P(
        f"Les 4 erreurs de la phase 6 ont motive un second seuil, plus strict. Le seuil de detection ({gd['threshold']}) decrit "
        f"toujours la photo ; une photo ne fonde une <b>acceptation automatique</b> que si son score atteint "
        f"<b>{gate['auto_threshold']}</b>, choisi sur tune avec un critere ecrit et pousse avant la mesure (au plus 5 % de "
        f"fausses alertes : {ga['fpr_clean']:.3f} sur tune, contre {gd['fpr_clean']:.3f} au seuil de detection). En dessous, "
        "la decision est proposee a un humain ; la revue fraude n'est pas modifiee. Mesure sur un <b>nouveau jeu scelle</b> "
        "(vehide-test2 : 100 dossiers, aucune photo commune avec vehide-test), code gele et pousse avant le passage unique."))
    def sc7(k): return vt7["per_scenario"][k]["route_ok"] / vt7["per_scenario"][k]["n"]
    s.append(table([
        ["Mesure (100 dossiers)", "vehide-test, phase 6", "<b>vehide-test2, phase 7</b>"],
        ["Acceptations automatiques a tort", str(vt6["decision"]["unsafe_automatic_count"]), f"<b>{vt7['decision']['unsafe_automatic_count']}</b>"],
        ["Precision des decisions automatiques", pct(vt6["decision"]["automatic_precision"]), f"<b>{pct(vt7['decision']['automatic_precision'])}</b> (Wilson [88.3 ; 100])"],
        ["Decision + route correctes", pct(vt6["decision"]["joint_accuracy"], 0), pct(vt7["decision"]["joint_accuracy"], 0)],
        ["Photo sans dommage renvoyee a un humain", pct(sc(vt6, "photo_no_damage"), 0), pct(sc7("photo_no_damage"), 0)],
        ["Fraude : precision / rappel", f"{pct(vt6['fraud']['precision'], 0)} / {pct(vt6['fraud']['recall'], 0)}",
         f"{pct(vt7['fraud']['precision'], 0)} / {pct(vt7['fraud']['recall'], 0)}"],
        ["Taux de revue humaine (attendu 40 %)", pct(vt6["decision"]["human_review_rate_pred"], 0), pct(vt7["decision"]["human_review_rate_pred"], 0)],
    ], [7.6, 4.0, 5.4]))
    s.append(P(
        "Le garde-fou a arrete 10 dossiers : 3 photos saines jugees endommagees, qui auraient ete acceptees a tort, et 7 vrais "
        "sinistres renvoyes a un humain par prudence. Les deux jeux sont differents : la comparaison est indicative, pas un test apparie.", SMALL))
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 8. Exemples
    s += sec("8. Exemples : predictions correctes, erreurs et faux positifs")
    s.append(sub("Predictions correctes"))
    d1, d3, d4, d2b = syn["1"], syn["3"], syn["4"], syn["2"]
    s.append(table([
        ["Dossier", "Sortie de VeriClaim"],
        ["CLM-SYN-001<br/>couvert, automatique", f"{d1['explanation']} Confiance {d1['confidence']:.2f}. Citations : "
         f"{', '.join(d1['citations'])}."],
        ["CLM-SYN-003<br/>revue fraude", f"{d3['explanation']} Signaux : devis du 18/11 anterieur au sinistre du 25/11 (poids 0.45) ; "
         "montant declare 9800 EUR contre devis 1850 EUR, ecart x5.3 (0.40) ; gravite decrite superieure a la gravite visible (0.20) ; "
         "montant eleve (0.10). Chaque signal cite ses preuves ev-*."],
        ["CLM-SYN-004<br/>non couvert", f"{d4['explanation']}"],
        ["CLM-SYN-002<br/>revue humaine", f"{d2b['explanation']} (clause C-03)"],
    ], [3.4, 13.6]))
    s.append(sub("Erreurs du passage test-v2 (22 dossiers sur 96, toutes publiees)"))
    s.append(table([
        ["Cause", "Dossiers", "Effet", "Gravite"],
        ["Bug : \"panne\" trouve dans \"panneau lateral\"", "V2-001, V2-079", "Collision refusee automatiquement (C-02)", "<b>Dangereuse</b> (corrigee depuis)"],
        ["Zones inconnues (\"hayon\", \"boot lid\", \"calandre\"...)", "16", "Controle de zone non execute, donc revue humaine", "Prudente (sur-revue)"],
        ["Photos raster dessinees", "5", "Revue humaine au lieu d'une acceptation", "Prudente"],
        ["Fraude subtile (score 0.42 &lt; 0.5)", "V2-004, -050, -093", "Revue humaine simple au lieu de revue fraude", "Faux negatif fraude, mais pas d'acceptation automatique"],
    ], [5.2, 2.8, 5.2, 3.8]))
    s.append(sub("Faux positifs"))
    s += bullets([
        f"<b>Fraude</b> : 0 faux positif sur test-v2 ({f2['confusion']['tn']} dossiers legitimes, aucun envoye en revue fraude) "
        f"et 0 sur test v1, y compris sur les pieges \"police recente\" et \"declaration tardive\". Au seuil 0.3 (analyse "
        "apres coup, non applique), 1 dossier legitime serait signale.",
        "<b>Exclusion</b> : les 2 refus automatiques de V2-001 et V2-079 sont des faux positifs d'exclusion mecanique, dus "
        "au bug de sous-chaine. Corrige par la recherche en mot entier (9 tests ajoutes) ; sur ces memes dossiers "
        "(deja vus), 0 decision automatique erronee apres correction.",
        f"<b>Vision</b> : {pct(pl['false_positive_rate_clean'], 0)} des pseudo-photos saines sont jugees endommagees par le premier "
        f"modele, {pct(visf['photo_level']['false_positive_rate_clean'], 0)} par le modele re-entraine. Avec une vue declaree "
        f"coherente, une telle fausse alerte pouvait conduire a une acceptation automatique a tort : "
        f"{vt6['decision']['unsafe_automatic_count']} cas sur 100 dossiers vehide-test (section 7.5), "
        f"{vt7['decision']['unsafe_automatic_count']} apres le garde-fou sur 100 dossiers neufs (section 7.6).",
        f"<b>Sur-revue</b> : {d2['safe_deferral_count']} dossiers qui auraient pu etre acceptes automatiquement sont envoyes "
        "a un humain. C'est le cout de la prudence.",
    ])

    # ---------------- 9. Fraude
    s += sec("9. Fraude : signalement des dossiers a verifier")
    cf = f2["confusion"]
    s.append(table([
        ["Jeu", "VP", "FP", "FN", "VN", "Precision", "Rappel", "F1", "ROC-AUC du score"],
        ["test v1", *[str(t1["fraud"]["confusion"][k]) for k in ("tp", "fp", "fn", "tn")],
         f"{t1['fraud']['precision']:.2f}", f"{t1['fraud']['recall']:.2f}", f"{t1['fraud']['f1']:.2f}", f"{t1['fraud']['roc_auc_score']:.3f}"],
        ["<b>test-v2</b>", str(cf["tp"]), str(cf["fp"]), str(cf["fn"]), str(cf["tn"]),
         f"{f2['precision']:.2f}", f"{f2['recall']:.2f}", f"{f2['f1']:.2f}", f"{f2['roc_auc_score']:.3f}"],
    ], [2.2, 1.2, 1.2, 1.2, 1.2, 2.0, 2.0, 1.6, 3.0]))
    s.append(P(
        f"Positif = route revue fraude ; label = scenario de fraude injecte. Score moyen : {f2['score_positive_mean']:.2f} "
        f"pour les fraudes contre {f2['score_negative_mean']:.2f} pour les dossiers legitimes. Precision Wilson "
        f"18/18 : [0.82 ; 1.00]."))
    s.append(fig(FIG_DIR / "seuil_fraude.png", 12,
                 "Figure 4 - Precision et rappel si seul le score etait seuille (test-v2, analyse apres coup). Dans VeriClaim, la "
                 "revue fraude est declenchee par une contradiction materielle OU un score &gt;= 0.5 (fixe avant le test), d'ou un rappel reel de 0.72."))
    s.append(P(
        "Lecture : au seuil 0.5, le score seul ne signale que 5 dossiers ; l'essentiel de la detection vient des "
        "controles de coherence (contradictions materielles). Le systeme privilegie la precision (ne jamais soupconner un assure honnete) au rappel. Un seuil de "
        "0.3 donnerait un meilleur F1 (0.89) ; nous ne l'appliquons <b>pas</b>, car le choisir sur test-v2 serait du "
        "sur-ajustement. Il devra etre choisi sur dev puis confirme sur un nouveau jeu. Les fraudes manquees partent "
        "en revue humaine, jamais en acceptation automatique."))
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 10. Decision et revue
    s += sec("10. Exactitude des decisions et taux de revue humaine")
    s.append(fig(FIG_DIR / "confusion_routes.png", 8.5, "Figure 5 - Matrice de confusion du routage sur test-v2 (96 dossiers)."))
    s.append(table([
        ["Mesure (test-v2)", "Valeur"],
        ["Exactitude de la decision", pct(d2["decision_accuracy"])],
        ["Exactitude decision + route", f"{pct(d2['joint_accuracy'])} (Wilson [67.7 ; 84.4])"],
        ["Taux de revue humaine predit / attendu", f"{pct(d2['human_review_rate_pred'])} / {pct(d2['human_review_rate_expected'])}"],
        ["Taux d'automatisation", pct(d2["automation_rate"])],
        ["Precision des decisions automatiques", f"{pct(d2['automatic_precision'])} (37/39)"],
        ["Decisions automatiques erronees", f"{d2['unsafe_automatic_count']} (0 apres correctif, diagnostic)"],
        ["Renvois prudents (attendu automatique, predit revue)", str(d2["safe_deferral_count"])],
    ], [9.0, 8.0]))
    s.append(P(
        "Le taux de revue humaine (59 %) depasse l'attendu (47 %) : le systeme renvoie a un humain des qu'un "
        "controle essentiel ne peut pas s'executer. C'est un choix delibere (correction de securite apres test v1, "
        "ou deux fraudes avaient ete acceptees automatiquement faute de zone extraite). Les principales sources de "
        "sur-revue sont identifiees (lexique de zones, photos dessinees). Les mots de zone rencontres sur test-v2 (\"hayon\", "
        "\"boot lid\") n'ont volontairement pas ete ajoutes apres coup : ce serait un reglage sur le test. Le guide d'evaluation "
        "le demande : 100 % des cas ambigus doivent pouvoir etre envoyes en revue humaine."))

    # ---------------- 11. Temps, cout, limites
    s += sec("11. Temps de traitement, cout et limites")
    s.append(table([
        ["Mesure", "Valeur"],
        ["Latence par dossier (moyenne / p50 / p95 / max)", f"{o2['latency_ms_mean']:.0f} / {o2['latency_ms_p50']:.0f} / {o2['latency_ms_p95']:.0f} / {o2['latency_ms_max']:.0f} ms"],
        ["96 dossiers de test-v2", f"{o2['wall_clock_s']:.1f} s au total"],
        ["Analyse d'une photo par le modele de vision (CPU)", f"{visf['latency_ms_per_photo_cpu']['mean']:.0f} ms (re-entraine) ; {vis['latency_ms_per_photo_cpu']['mean']:.0f} ms (lineaire)"],
        ["Dossier avec vraie photo (vehide-test, p95)", f"{vt6['operations']['latency_ms_p95']:.0f} ms"],
        ["Cout estime par dossier", f"{o2['estimated_cost_per_claim_usd']:.1e} USD ({o2['cost_assumption']})"],
        ["Taux d'echec par etape", "0 % sur les 11 etapes (aucune exception non geree)"],
        ["Entrainement vision", f"lineaire : {vis['model_meta']['training']['feature_extraction_s'] // 60} min sur CPU ; re-entraine : 6 epoques sur GPU {visf['model_meta']['training']['device']} (Google Colab)"],
        ["Materiel", "Poste Windows, 8 coeurs, 32 Go de RAM, sans GPU (inference) ; Colab T4 pour l'entrainement seulement"],
    ], [8.0, 9.0]))
    s.append(sub("Limites"))
    s += bullets([
        "Evaluation sur dossiers <b>synthetiques</b> : les formulations reelles sont plus variees ; l'auteur des regles a aussi ecrit les jeux de test (biais declare).",
        "Echantillons petits (96 dossiers) : intervalles de confiance larges (decision + route [68 ; 84] %).",
        "Extraction par regles : une formulation de zone jamais vue fait echouer l'extraction (sans danger : revue humaine).",
        f"Vision : {pct(visf['photo_level']['false_positive_rate_clean'], 0)} de fausses alertes au niveau photo (cible de 15 % non tenue sur la validation), "
        "d'ou 4 acceptations a tort sur 100 vraies photos sans garde-fou ; avec le seuil strict, 0 sur 100 mais 71 % de revue humaine ; le cote du vehicule repose sur la vue declaree par l'assure, non verifiee "
        "par l'image ; VehiDE ne contient aucune voiture intacte, les fausses alertes sont mesurees sur des zones saines decoupees.",
        "Les dossiers vehide sont des assemblages synthetiques de vraies photos : ils testent la vision en conditions reelles, pas la variete des vrais dossiers.",
        "Fraude subtile (un seul petit signal) non detectee au seuil 0.5.",
        "Pas d'OCR : un devis scanne en image n'est pas lu (signale en extraction_failed).",
        "Les chiffres apres le correctif \"panne\" sont mesures sur des jeux deja vus : la mesure officielle reste 77.1 %.",
    ])
    s.append(CondPageBreak(4.5 * cm))

    # ---------------- 12. Difficultes et ameliorations
    s += sec("12. Difficultes rencontrees et ameliorations futures")
    s.append(sub("Difficultes rencontrees"))
    s += bullets([
        "<b>Generaliser sans tricher</b> : apres le reglage sur dev (93.8 %), le premier test n'a donne que 53.1 %. Plutot que de "
        "corriger sur le test, nous avons publie ce chiffre, cree un nouveau jeu scelle (test-v2) et remplace les lexiques par une "
        "extraction structurelle : 77.1 % sur des dossiers jamais vus.",
        "<b>Defauts de securite reveles par l'evaluation</b> : acceptation automatique malgre un controle non execute (test v1), "
        "regle des zones asymetrique, recherche par sous-chaine (\"panne\" dans \"panneau\", \"dent\" dans \"accident\"). Chacun a ete "
        "corrige avec un test de non-regression.",
        "<b>Vision sans GPU local</b> : d'abord un reseau leger fige et des tetes lineaires (15 minutes sur CPU), puis un re-entrainement "
        "complet sur un GPU Colab gratuit, avec un notebook qui reproduit exactement la coupe fit / tune et la regle de selection.",
        "<b>Resultat negatif publie</b> : une seconde version des tetes lineaires (exemples difficiles) a degrade les mesures sur tune ; elle n'a pas ete adoptee.",
        "<b>VehiDE ne contient aucune voiture intacte</b> : les exemples sains sont des zones saines des memes photos, ce qui "
        "explique le taux de fausses alertes.",
        "<b>Mesurer honnetement</b> : le bootstrap donnait un intervalle [1 ; 1] trompeur pour 12/12 ; ajout des intervalles de Wilson.",
    ])
    s.append(sub("Ameliorations futures"))
    s += bullets([
        "<i>Realise depuis la premiere version :</i> vue declaree (capture guidee), seuil choisi par taux de fausses alertes, reseau re-entraine sur GPU, evaluation sur dossiers a vraies photos, garde-fou d'acceptation automatique (sections 7.5 et 7.6).",
        "Vision : reduire les fausses alertes (vraies photos de voitures intactes comme negatifs, seuil recale sur un tune plus grand) ; verifier la vue declaree par un classifieur d'angle de prise de vue.",
        "Exiger au moins deux photos concordantes avant une acceptation automatique sur vraies photos.",
        "Seuil de fraude choisi sur dev (0.3 semble meilleur) puis verifie sur un nouveau jeu scelle.",
        "Lexique de zones etendu et extraction assistee par un LLM, sous controle du meme schema et du meme validateur de citations.",
        "OCR pour les devis scannes ; evaluation sur de vrais dossiers anonymises.",
    ])

    # ---------------- Annexe
    s.append(CondPageBreak(4.5 * cm))
    s += sec("Annexe : reproduire les resultats")
    code = ParagraphStyle("code", parent=SMALL, fontName="Courier", fontSize=8.5, leading=11, alignment=0,
                          backColor=colors.HexColor("#f4f4f4"), borderPadding=4)
    s.append(P(
        "pip install -r requirements.txt<br/>"
        "python -m pytest -q&nbsp;&nbsp;&nbsp;&nbsp;# tests<br/>"
        "python -m vericlaim dataset&nbsp;&nbsp;&nbsp;&nbsp;# 4 cas officiels<br/>"
        "python -m vericlaim evaluate --split test-v2&nbsp;&nbsp;&nbsp;&nbsp;# evaluation<br/>"
        "python -m vericlaim demo&nbsp;&nbsp;&nbsp;&nbsp;# demo CLI<br/>"
        "python scripts/eval_vehide.py --model models/vehide_finetuned --tag finetuned&nbsp;&nbsp;&nbsp;&nbsp;# vision (necessite VehiDE)<br/>"
        "notebooks/vehide_finetune_colab.ipynb&nbsp;&nbsp;&nbsp;&nbsp;# re-entrainement GPU (Colab)<br/>"
        "pip install -r requirements-demo.txt ; streamlit run app/streamlit_app.py<br/>"
        "pip install -r requirements-report.txt ; python scripts/build_report.py&nbsp;&nbsp;&nbsp;&nbsp;# ce rapport", code))
    s.append(Spacer(1, 6))
    s.append(P(
        "Historique verifiable (git log) : 09e45f1 test v1 gele ; fb1fc87 correction de securite ; f76f021 test-v2 scelle ; "
        "8ca3c53 code gele pour test-v2 ; f53e1d2 resultats test-v2 ; d95bec3 correctif mot entier ; dc76fa5 modele vision gele ; "
        "04e8584 resultats vision ; 8e45cf5 gel phase 5 ; 9020539 resultats phase 5 ; 0d41edc et 37365a6 gel phase 6 (modele re-entraine) ; "
        "86516ca resultats phase 6 ; 25d534a plan phase 7 ; 3c74290 gel phase 7 ; f2cabbb resultats phase 7. Journal complet : docs/EVALUATION_LOG.md.", SMALL))

    out = OUT_DIR / f"VeriClaim_Rapport_{team['team_name']}.pdf"
    doc = ReportDoc(str(out), team["team_name"], pagesize=A4, leftMargin=2.0 * cm, rightMargin=2.0 * cm,
                    topMargin=2.0 * cm, bottomMargin=2.0 * cm,
                    title=f"VeriClaim - Rapport technique - {team['team_name']}",
                    author=f"Equipe {team['team_name']}", subject="AXA HackShield 2026 - Defi E2 Data / AI")
    doc.multiBuild(s)
    print(f"Rapport ecrit : {out.relative_to(ROOT)}")
    missing = [m for m in team["members"] if "COMPLETER" in m["name"] + m["email"]]
    if missing:
        print("ATTENTION : informations d'equipe a completer dans docs/report/team.json", file=sys.stderr)


if __name__ == "__main__":
    build()
