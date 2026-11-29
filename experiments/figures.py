"""Stage 3: figures and LaTeX tables from results/results.json."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = json.load(open(ROOT / "results" / "results.json"))
FIG = ROOT / "paper" / "figs"
TAB = ROOT / "paper" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]   # validated categorical slots 1-5
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "legend.frameon": False, "savefig.bbox": "tight"})
SUBJ = sorted(R["cost"])
NICE = {s: s for s in SUBJ}


def nanmean(xs):
    xs = [x for x in xs if x == x]
    return float(np.mean(xs)) if xs else float("nan")


# ---------------------------------------------------------------- Fig: tau vs size
sizes = ["5", "10", "20", "40"]
pairs = [("branch_MS", "branch cov. vs MS"), ("stmt_MS", "statement cov. vs MS"),
         ("MS_FD", "MS vs fault detection"), ("branch_FD", "branch cov. vs fault detection")]
fig, ax = plt.subplots(figsize=(3.4, 2.2))
for k, (key, lab) in enumerate(pairs):
    m = [nanmean([R["rq12"]["controlled"][s][z][key][0] for s in SUBJ]) for z in sizes]
    sd = [np.nanstd([R["rq12"]["controlled"][s][z][key][0] for s in SUBJ]) for z in sizes]
    off = 1 + (k - 1.5) * 0.03
    ax.errorbar([int(z) * off for z in sizes], m, yerr=sd, color=C[k], lw=2, marker="o", ms=4,
                capsize=2, label=lab)
ax.set_xscale("log", base=2)
ax.set_xticks([5, 10, 20, 40], ["5", "10", "20", "40"])
ax.set_xlabel("suite size (tests, held fixed)")
ax.set_ylabel(r"Kendall $\tau_b$ (mean $\pm$ sd, 11 subjects)")
ax.set_ylim(-0.1, 0.8)
ax.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2)
fig.savefig(FIG / "tau_size.pdf")
plt.close(fig)

# ---------------------------------------------------------------- Fig: scatter (size 10)
show = ["dates", "textproc", "numtheory", "shipping"]
fig, axs = plt.subplots(1, 4, figsize=(7.1, 1.75), sharey=True)
for ax, s in zip(axs, show):
    b = np.array(R["rq12"].get("scatter10", R.get("scatter10"))[s]) if "scatter10" in R["rq12"] else np.array(R["scatter10"][s])
    ax.scatter(b[:, 1], b[:, 2], s=8, color=C[0], alpha=0.45, edgecolors="none")
    t = R["rq12"]["controlled"][s]["10"]["branch_MS"][0]
    ax.set_title(f"{s}  ($\\tau_b$={t:.2f})", fontsize=7.5, color=INK)
    ax.set_xlabel("branch coverage")
axs[0].set_ylabel("mutation score")
fig.savefig(FIG / "scatter10.pdf")
plt.close(fig)

# ---------------------------------------------------------------- Fig: adequacy
crit = ["SC", "BC", "MC-sel", "MC"]
labels = ["statement", "branch", "selective\nmutation", "full\nmutation"]
fd = [nanmean([R["rq3"][s][c][4] for s in SUBJ]) for c in crit]
fdr = [nanmean([R["rq3"][s]["RND~" + c][4] for s in SUBJ]) for c in crit]
size = [nanmean([R["rq3"][s][c][0] for s in SUBJ]) for c in crit]
x = np.arange(len(crit))
fig, ax = plt.subplots(figsize=(3.4, 2.2))
ax.bar(x - 0.19, fd, 0.36, color=C[0], label="criterion-adequate suite")
ax.bar(x + 0.19, fdr, 0.36, color=C[1], label="random suite, same size")
for i in range(len(crit)):
    ax.text(x[i] - 0.19, fd[i] + 0.012, f"{fd[i]:.2f}", ha="center", fontsize=6, color=INK)
    ax.text(x[i] + 0.19, fdr[i] + 0.012, f"{fdr[i]:.2f}", ha="center", fontsize=6, color=INK2)
ax.set_xticks(x, [f"{l}\n(n={n:.1f})" for l, n in zip(labels, size)], fontsize=6.5)
ax.set_ylim(0, 1.08)
ax.set_ylabel("fraction of real faults detected")
ax.legend(fontsize=6.5, loc="upper left")
ax.grid(axis="x", visible=False)
fig.savefig(FIG / "adequacy.pdf")
plt.close(fig)

# ---------------------------------------------------------------- Fig: operators
ops = ["AOR", "ROR", "CRP", "RVR", "CNG", "SDL", "AUG", "COR", "BCR"]
ops = [o for o in ops if o in R["ops"]]
gen = np.array([R["ops"][o].get("generated", 0) for o in ops])
dom = np.array([R["ops"][o].get("dominator", 0) for o in ops])
kil = np.array([R["ops"][o].get("killable", 0) for o in ops])
fig, ax = plt.subplots(figsize=(3.4, 2.1))
y = np.arange(len(ops))[::-1]
ax.barh(y, gen, 0.7, color=C[0], label="generated")
ax.barh(y, dom, 0.7, color=C[1], label="dominator (non-redundant)")
for yi, g, d in zip(y, gen, dom):
    ax.text(g + 8, yi, f"{int(d)}/{int(g)}", va="center", fontsize=6, color=INK2)
ax.set_yticks(y, ops)
ax.set_xlabel("mutants (all subjects)")
ax.set_xlim(0, gen.max() * 1.18)
ax.legend(fontsize=6.5, loc="lower right")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "operators.pdf")
plt.close(fig)

# ---------------------------------------------------------------- Fig: strategies
fig, ax = plt.subplots(figsize=(7.1, 1.9))
x = np.arange(len(SUBJ))
for k, st in enumerate(["RAND", "BVA", "ART"]):
    v = [R["rq4"][s]["mean"][st][3] for s in SUBJ]
    ax.bar(x + (k - 1) * 0.27, v, 0.25, color=C[k], label=st)
ax.set_xticks(x, SUBJ, rotation=25, ha="right")
ax.set_ylabel("faults detected (fraction)")
ax.set_ylim(0, 1.05)
ax.legend(ncol=3, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 1.2))
ax.grid(axis="x", visible=False)
fig.savefig(FIG / "strategies.pdf")
plt.close(fig)


# ================================================================== tables
def f2(v):
    return "--" if v != v else f"{v:.2f}"


def star(t):
    v, p = t
    if v != v:
        return "--"
    return f"{v:.2f}" + ("" if p < 0.05 else "$^\\dagger$")


# Table: subjects
rows = []
tot = np.zeros(9)
for s in SUBJ:
    c = R["cost"][s]
    vals = [c["loc"], c["funcs"], c["stmts"], c["decisions"], c["tests"], c["mutants"],
            c["executed_mutants"] - c["survived"], c["faults"], c["faults_valid"]]
    tot += vals
    rows.append(f"{s} & " + " & ".join(str(int(v)) for v in vals) + r" \\")
rows.append(r"\midrule Total & " + " & ".join(str(int(v)) for v in tot) + r" \\")
(TAB / "subjects.tex").write_text("\n".join(rows))

# Table: correlations
rows = []
for s in SUBJ:
    u = R["rq12"]["uncontrolled"][s]
    cc = R["rq12"]["controlled"][s]["10"]
    rows.append(f"{s} & {star(u['size_MS'])} & {star(u['branch_MS'])} & {star(u['MS_FD'])} & "
                f"{star(cc['stmt_MS'])} & {star(cc['branch_MS'])} & {star(cc['MS_FD'])} & {star(cc['branch_FD'])} \\\\")
mean = lambda path: nanmean([path(s) for s in SUBJ])
u = R["rq12"]["uncontrolled"]
c10 = lambda s: R["rq12"]["controlled"][s]["10"]
rows.append(r"\midrule Mean & " + " & ".join(f2(mean(fn)) for fn in [
    lambda s: u[s]["size_MS"][0], lambda s: u[s]["branch_MS"][0], lambda s: u[s]["MS_FD"][0],
    lambda s: c10(s)["stmt_MS"][0], lambda s: c10(s)["branch_MS"][0], lambda s: c10(s)["MS_FD"][0],
    lambda s: c10(s)["branch_FD"][0]]) + r" \\")
(TAB / "corr.tex").write_text("\n".join(rows))

# Table: adequacy per subject
rows = []
for s in SUBJ:
    r = R["rq3"][s]
    cells = []
    for c in ["SC", "BC", "MC-sel", "MC"]:
        cells.append(f"{r[c][0]:.1f} & {r[c][4]:.2f} & {r['RND~' + c][4]:.2f}")
    rows.append(f"{s} & " + " & ".join(cells) + r" \\")
cells = []
for c in ["SC", "BC", "MC-sel", "MC"]:
    cells.append(f"{mean(lambda s: R['rq3'][s][c][0]):.1f} & {mean(lambda s: R['rq3'][s][c][4]):.2f} & "
                 f"{mean(lambda s: R['rq3'][s]['RND~' + c][4]):.2f}")
rows.append(r"\midrule Mean & " + " & ".join(cells) + r" \\")
(TAB / "adequacy.tex").write_text("\n".join(rows))

# Table: operators
rows = []
for o in ops:
    d = R["ops"][o]
    g, k = d.get("generated", 0), d.get("killable", 0)
    rows.append(f"{o} & {int(g)} & {int(d.get('tce_equiv_dup', 0))} & {int(g - k - d.get('tce_equiv_dup', 0))} & "
                f"{d.get('kill_rate_sum', 0) / max(k, 1):.2f} & {int(d.get('dominator', 0))} & "
                f"{100 * d.get('dominator', 0) / max(k, 1):.1f} \\\\")
(TAB / "operators.tex").write_text("\n".join(rows))

# Table: strategies
rows = []
for s in SUBJ:
    r = R["rq4"][s]
    m = r["mean"]
    rows.append(f"{s} & " + " & ".join(f"{m[st][1]:.2f}" for st in ["RAND", "BVA", "ART"]) + " & " +
                " & ".join(f"{m[st][2]:.2f}" for st in ["RAND", "BVA", "ART"]) + " & " +
                " & ".join(f"{m[st][3]:.2f}" for st in ["RAND", "BVA", "ART"]) +
                f" & {r['A12_BVA_vs_RAND'][3]:.2f} & {r['A12_ART_vs_RAND'][3]:.2f} \\\\")
cells = []
for k in (1, 2, 3):
    for st in ["RAND", "BVA", "ART"]:
        cells.append(f"{mean(lambda s: R['rq4'][s]['mean'][st][k]):.2f}")
cells.append(f"{mean(lambda s: R['rq4'][s]['A12_BVA_vs_RAND'][3]):.2f}")
cells.append(f"{mean(lambda s: R['rq4'][s]['A12_ART_vs_RAND'][3]):.2f}")
rows.append(r"\midrule Mean & " + " & ".join(cells) + r" \\")
(TAB / "strategies.tex").write_text("\n".join(rows))
print("figures and tables written")
