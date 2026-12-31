"""Shared look of the figures."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, GREY = "#1f2328", "#6b7280"
BLUE, ORANGE = "#2a78d6", "#eb6834"

plt.rcParams.update({
    "font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 9,
    "axes.titlesize": 9, "axes.titlelocation": "left", "axes.labelcolor": INK,
    "axes.edgecolor": GREY, "axes.linewidth": 0.5, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": "#e6e8eb", "grid.linewidth": 0.5,
    "xtick.color": GREY, "ytick.color": GREY, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
    "legend.frameon": False, "lines.linewidth": 1.3, "savefig.dpi": 220, "savefig.bbox": "tight",
})
