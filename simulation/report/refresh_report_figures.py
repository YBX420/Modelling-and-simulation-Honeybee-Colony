"""Lay out the report figures from the committed plots and verification results.

Run with python report/refresh_report_figures.py from any directory. This only reads
the saved PNGs and checks.json. It does not import or execute the notebook.
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


OUTPUTS = Path(__file__).resolve().parents[1] / "outputs"
FIGURES = OUTPUTS / "figures"
BLUE = "#0072B2"
ORANGE = "#E69F00"
INK = "#242932"


def verification_results():
    return json.loads((OUTPUTS / "checks.json").read_text(encoding="utf-8"))


def read_plot(name, size):
    with Image.open(FIGURES / f"{name}.png") as image:
        if image.size != size:
            raise ValueError(f"{name}: expected the saved {size} layout, got {image.size}")
        return np.array(image.convert("RGB"))


def clear_ink(image, box, keep=None, background=255):
    """Clear the old label in a saved panel, preserving any curve under it."""
    left, top, right, bottom = box
    patch = image[top:bottom, left:right]
    if keep is None:
        patch[:] = background
    else:
        patch[~keep(patch)] = background


def drawing(image, width=None, height=None):
    image_height, image_width = image.shape[:2]
    width, height = width or image_width, height or image_height
    dpi = 150
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi, facecolor="white")
    page = fig.add_axes((0, 0, 1, 1))
    page.imshow(image, extent=(0, image_width, image_height, 0), interpolation="none")
    page.set(xlim=(0, width), ylim=(height, 0), aspect="auto")
    page.axis("off")
    return fig, page


def label(page, x, y, text, size=7.4, color=INK):
    page.text(x, y, text, fontsize=size, color=color, va="center")


def swatch(page, x, y, color, text, style="-"):
    page.plot([x, x + 29], [y, y], color=color, lw=1.4, ls=style)
    label(page, x + 38, y, text)


def curve_ink(image, box, rgb, background=255):
    """Locate a saved curve through the few columns crossed by a label."""
    left, top, right, bottom = box
    rgb = np.asarray(rgb, dtype=float)
    patch = image[top:bottom, left:right].astype(float)
    # Estimate the opacity of the known curve colour over the saved backdrop.
    direction = np.asarray(background, dtype=float)-rgb
    opacity = ((background-patch)*direction).sum(axis=2) / (direction**2).sum(axis=-1)
    expected = background-opacity[:, :, None]*direction
    opacity[(np.abs(patch-expected).max(axis=2)>6) | (opacity<.25)] = 0
    columns = opacity.sum(axis=0)>0
    x = np.arange(left,right)+.5
    y = (np.arange(top,bottom)+.5) @ opacity[:, columns] / opacity[:, columns].sum(axis=0)
    # Fit the visible centres locally to bridge masked pixels smoothly.
    fit = np.polynomial.Polynomial.fit(x[columns],y,3)
    return x, fit(x)


def save(fig, name):
    fig.savefig(FIGURES / f"{name}-report.png")
    plt.close(fig)


def khoury():
    image = read_plot("khoury", (1639, 489))

    # The blue and orange trajectories pass through the old grey annotations.
    overlap = (750, 150, 884, 181)
    x, y = curve_ink(image, overlap, (0, 114, 178))
    clear_ink(image, (695, 116, 1053, 334), keep=lambda p: np.ptp(p, axis=2) > 5)
    clear_ink(image, overlap)
    # The total-adult trace and the equilibrium guide run between these strips.
    clear_ink(image, (940, 49, 1091, 93))
    clear_ink(image, (940, 103, 1091, 115))
    image[97:103, 980:1050] = image[97:103, 1050:1075].min(axis=1, keepdims=True)
    clear_ink(image, (391, 98, 554, 114), background=(253, 253, 253))
    clear_ink(image, (1406, 50, 1627, 118))

    fig, page = drawing(image, height=531)
    page.plot(x, y, color=BLUE, lw=1.15, solid_capstyle="butt")
    label(page, 392, 107, "Stable node")
    swatch(page, 1414, 62, BLUE, "Stable colony")
    swatch(page, 1414, 84, ".35", "Unstable extinction", "--")
    swatch(page, 1414, 106, ".35", "Stable extinction")
    swatch(page, 670, 509, BLUE, "Hive workers")
    swatch(page, 818, 509, ORANGE, "Foragers")
    swatch(page, 938, 509, "black", "All adults")
    save(fig, "khoury")


def seasonal_fold():
    # Keep the saved time series in panel a. Panel b compares the two checked
    # fold thresholds directly, without redrawing the equilibrium branches.
    image = read_plot("seasonal_fold", (1577, 502))[:, :850]
    checks = verification_results()["checks"]
    values = [checks[key]["actual"] for key in ("Booton fold", "Seasonal Booton fold")]

    fig, page = drawing(image, width=1577)
    panel = fig.add_axes((.66, .19, .31, .65))
    bars = panel.barh([1, 0], values, height=.42, color=["#7D8794", BLUE])
    panel.set(
        xlim=(0, 335), ylim=(-.5, 1.5),
        xticks=[0, 100, 200, 300],
        yticks=[1, 0], yticklabels=["Constant laying", "Seasonal laying"],
        xlabel="Stress at the fold $\\mu$, bees/day",
    )
    panel.tick_params(axis="both", labelsize=9)
    panel.tick_params(axis="y", length=0, pad=9)
    panel.spines[["left", "right", "top"]].set_visible(False)
    panel.spines["bottom"].set_color("#8b9298")
    panel.set_axisbelow(True)
    panel.grid(axis="x", color="#e5e7e9", linewidth=.7)
    for bar, value in zip(bars, values, strict=True):
        panel.text(value+7, bar.get_y()+bar.get_height()/2, f"{value:.1f}",
                   va="center", fontsize=10, color=INK, weight="bold")
    page.text(1276, 28, "(b) Seasonal laying lowers the fold", ha="center",
              va="center", fontsize=10.5, color=INK)
    save(fig, "seasonal_fold")


def seasonal_infestation():
    image = read_plot("seasonal_infestation", (1264, 689))
    # The 1,000-adult label sits on the forager line. The caption identifies
    # the dashed guide, leaving only the line in the plot.
    overlap = (115, 308, 201, 325)
    x, y = curve_ink(image, overlap, (230, 159, 0))
    clear_ink(image, overlap)
    fig, page = drawing(image)
    page.plot(x, y, color=ORANGE, lw=1.1, solid_capstyle="butt")
    save(fig, "seasonal_infestation")


def solver_verification():
    methods = verification_results()["methods"]
    roundoff = methods["roundoff"]
    steps = np.array(roundoff["steps"])
    rk4 = np.array(methods["rk4"])
    rkf45 = np.array(methods["rkf45"])

    fig, (error, work) = plt.subplots(
        1, 2, figsize=(10.5, 4.1), dpi=150, layout="constrained"
    )
    error.loglog(steps, roundoff["float64"], "o-", color=BLUE, ms=4,
                 label="RK4 double precision")
    error.loglog(steps, roundoff["float32"], "s-", color="#D55E00", ms=4,
                 label="RK4 single precision")
    reference = roundoff["float64"][2]*(steps/steps[2])**4
    error.loglog(steps, reference, "k:", lw=1.3, label=r"$h^4$ guide")
    error.axhline(roundoff["reference_spread"], color=".45", ls="-.", lw=1,
                  label="Reference accuracy")
    error.set(title="(a) Convergence and round-off", xlabel="Step size $h$, days",
              ylim=(1e-12, 1e2))

    work.loglog(rk4[:, 2], rk4[:, 1], "o-", color=BLUE, ms=5,
                label="RK4 fixed step")
    work.loglog(rkf45[:, 2], rkf45[:, 1], "s-", color="#D55E00", ms=5,
                label="RKF45 adaptive")
    work.set(title="(b) Cost of accuracy", xlabel="Right-hand-side evaluations")
    for panel in (error, work):
        panel.set_ylabel("Endpoint error, bees")
        panel.spines[["top", "right"]].set_visible(False)
        panel.legend(loc="upper center", bbox_to_anchor=(.5, -.21), frameon=False,
                     fontsize=8.5, ncols=2)
    save(fig, "solver_verification")


def invasion():
    result = json.loads((OUTPUTS / "cache" / "invasion.json").read_text(encoding="utf-8"))
    days = np.array(result["days"])
    efficacy = np.array(result["efficacy"])
    row = next(row for row in result["rows"] if row["brood_days"] == 183)
    fig, (rate, need) = plt.subplots(1, 2, figsize=(11.5, 3.8), dpi=150,
                                     layout="constrained", gridspec_kw={"width_ratios": [1.25, 1]})
    rate.axvspan(105,288,color="#f3ead7",alpha=.8,linewidth=0)
    need.axvspan(105,110,color="#f3ead7",alpha=.8,linewidth=0)
    for kill, color in [(.95,BLUE),(.99,"#008A68")]:
        column = np.argmin(abs(efficacy-kill))
        for grid, style, method in [("soft","-","phoretic only"),("harsh","--","cap-penetrating")]:
            rate.semilogy(days, np.asarray(row["grids"][grid])[:,column], style,
                          color=color, lw=1.5, label=f"{kill:.0%} kill, {method}")
    rate.axhline(1, color=INK, lw=.9)
    rate.set(xlim=(0,364), ylim=(.05,150), xlabel="Treatment day",
             ylabel="Yearly mite multiplier $\\rho$", title="(a) One treatment in a 183-day brood season")
    rate.legend(loc="upper left", fontsize=8)

    for season, color in zip(result["rows"], ["#56B4E9",ORANGE,BLUE], strict=True):
        winter = days < 196.5-season["brood_days"]/2
        target = []
        for values in np.asarray(season["grids"]["soft"])[winter]:
            below = np.flatnonzero(values<=1)
            if not below.size:
                target.append(np.nan)
            elif below[0]==0:
                target.append(0)
            else:
                j = below[0]
                y0, y1 = np.log(values[j-1:j+1])
                target.append(100*(efficacy[j-1]+(efficacy[j]-efficacy[j-1])*y0/(y0-y1)))
        need.plot(days[winter], target, color=color, lw=1.8,
                  label=f"{season['brood_days']:g}-day brood season")
    need.set(xlim=(0,110), ylim=(94,100), xlabel="Treatment day in late winter",
             ylabel="Phoretic kill for $\\rho=1$ (%)", title="(b) Kill needed by brood season length")
    need.legend(loc="center right", bbox_to_anchor=(.97,.37), frameon=False, fontsize=8)
    for ax in (rate,need):
        ax.spines[["top","right"]].set_visible(False)
    save(fig, "invasion")


def counterexample():
    image = read_plot("counterexample", (1135, 664))

    # Shorten the callout beside the healthy trace. That trace is green;
    # the old callout is blue. Restore the two original backdrop colours.
    def green(p):
        red, green, blue = p.astype(int).transpose(2,0,1)
        return (green>red+8) & (green>blue+3)

    overlap = (557, 188, 591, 240)
    tint = (253, 247, 235)
    backdrop = np.where((np.arange(557,591)<568)[:, None], (255,255,255), tint)
    x, y = curve_ink(image, overlap, (0, 158, 115), backdrop)
    clear_ink(image, (466, 197, 568, 235), keep=green)
    clear_ink(image, (568, 197, 730, 235), keep=green, background=tint)
    clear_ink(image, (557, 188, 568, 240))
    clear_ink(image, (568, 188, 591, 240), background=tint)
    fig, page = drawing(image)
    page.plot(x,y,color="#009E73",lw=1.45,solid_capstyle="butt")
    label(page, 476, 225, "Day 324", 7.7, BLUE)
    save(fig, "counterexample")


if __name__ == "__main__":
    khoury()
    seasonal_fold()
    seasonal_infestation()
    solver_verification()
    invasion()
    counterexample()
