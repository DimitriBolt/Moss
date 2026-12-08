"""Draw the teaching diagrams. All example coordinates are synthetic."""
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
from scipy.optimize import minimize_scalar

OUT = Path(__file__).resolve().parent / "figures"
INK, TEAL, BLUE, GREEN, ORANGE = "#193243", "#007A78", "#155C9A", "#19814E", "#D16C17"
mpl.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "pdf.fonttype": 42})


def map_u(x, k):
    return x / (1 + k * (x * x).sum(axis=1, keepdims=True))


def map_d(x, k):
    return 2 * x / (1 + np.sqrt(1 - 4 * k * (x * x).sum(axis=1, keepdims=True)))


def tangential(x):
    a, b = x.T
    r2 = a*a + b*b
    p, q = .10, -.065
    return x + np.column_stack((2*p*a*b + q*(r2+2*a*a), p*(r2+2*b*b) + 2*q*a*b))


def flat(ax, lim):
    ax.set(aspect="equal", xlim=lim, ylim=lim)
    ax.axis("off")


def save(fig, name):
    fig.savefig(OUT / (name + ".pdf"), bbox_inches="tight", pad_inches=.035)
    plt.close(fig)


def grids():
    fig, axes = plt.subplots(1, 5, figsize=(11, 2.4), gridspec_kw={"wspace": .12})
    params = np.linspace(-.60, .60, 121)
    lines = []
    for pos in np.linspace(-.60, .60, 7):
        a = np.column_stack((params, np.full_like(params, pos)))
        lines.extend([a, a[:, ::-1]])
    transforms = [lambda x: x, lambda x: map_d(x, -.9), lambda x: map_d(x, .32),
                  tangential, lambda x: x/(1 + .36*x[:, 1:2])]
    for i, (ax, name, transform) in enumerate(zip(axes, ["Undistorted", "Barrel", "Pincushion",
                                                          "Tangential", "Perspective"], transforms)):
        flat(ax, (-1., 1.))
        color = TEAL if i in (1, 2) else INK
        # Use one scale within each panel. All grids begin with the same straight mesh.
        curves = [transform(line) for line in lines]
        extent = max(np.max(np.abs(c)) for c in curves)
        for curve in curves:
            ax.plot(*(curve/extent*.80).T, lw=1.6, color=color)
        ax.set_title(name, color=color, fontsize=14, weight="bold", pad=0)
        if i in (1,2):
            ax.add_patch(Rectangle((-1,-.99),2,1.98,facecolor="#EAF5F2",edgecolor="none",zorder=-1))
    save(fig, "geometry_types")


def rays():
    fig, ax = plt.subplots(figsize=(6.5, 2.7))
    p = np.linspace(-1.2, 1.2, 81)
    line = np.column_stack((p, np.full_like(p, .68)))
    bent = map_d(line, -.45)
    ax.plot(*line.T, color=INK, lw=2.3, label="Straight edge")
    ax.plot(*bent.T, color=TEAL, lw=2.8, label="Distorted edge")
    for idx in (0, 20, 60, 80):
        a, b = line[idx], bent[idx]
        ax.plot([0,b[0]], [0,b[1]], color="#CAD4D8", lw=1, zorder=0)
        ax.annotate("",xy=b,xytext=a,arrowprops=dict(arrowstyle="-|>", color=ORANGE,lw=1.7))
    ax.plot([-1.25,1.25],[.20,-.20],"--",color=INK,lw=1.3)
    ax.plot(0,0,"o",color=INK,ms=5)
    ax.text(.035,-.14,"Center",fontsize=11)
    ax.set(aspect="equal",xlim=(-1.32,1.32),ylim=(-.25,.79))
    ax.axis("off")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,1.28),ncol=2,frameon=False,fontsize=11)
    save(fig,"radial_rays")


def tls(points):
    centered = points - points.mean(axis=0)
    _, _, axes = np.linalg.svd(centered, full_matrices=False)
    normal = axes[-1]
    signed = centered @ normal
    feet = points - signed[:, None]*normal
    return feet, signed


def estimation():
    t = np.linspace(-.98,.98,15)
    ideal = [np.column_stack((t, np.full_like(t,.69))),
             np.column_stack((np.full_like(t,-.80), t*.73-.10)),
             np.column_stack((np.full_like(t,.82), t*.73-.10))]
    rng = np.random.default_rng(637)
    groups = [map_d(g,-.23)+rng.normal(0,.003,g.shape) for g in ideal]
    def loss(k):
        return sum(np.mean(tls(map_u(g,k))[1]**2) for g in groups)
    best = minimize_scalar(loss,bounds=(-.25,.25),method="bounded",
                           options={"xatol":1e-13}).x
    trial = -.09
    assert loss(0) > loss(trial) > loss(best)
    fig, axes = plt.subplots(1,3,figsize=(11,3.5))
    for i,(ax,k,title) in enumerate(zip(axes,[0,trial,best],
                                 ["A   Distorted","B   Trial correction","C   Optimal correction"])):
        flat(ax,(-1.09,1.09))
        ax.set_title(title,fontsize=16,weight="bold",loc="center",pad=2)
        for label,g in zip("TLR",groups):
            points=map_u(g,k)
            if i:
                feet,signed=tls(points)
                ax.plot(*feet.T,c=GREEN,lw=1.6)
                ax.add_collection(LineCollection(list(zip(points,feet)),colors=ORANGE,linewidths=2))
                if label=="T":
                    inset=ax.inset_axes([.24,.35,.52,.21])
                    # Express T in its local line frame; enlarge the normal coordinate only.
                    along=(feet-feet[0]) @ ((feet[-1]-feet[0])/np.linalg.norm(feet[-1]-feet[0]))
                    inset.axhline(0,color=GREEN,lw=1.4)
                    inset.vlines(along,0,signed,color=ORANGE,lw=1.4)
                    inset.scatter(along,signed,s=7,c=BLUE,zorder=3)
                    inset.set(xlim=(-.04,2.04),ylim=(-.05,.05),xticks=[],yticks=[])
                    for spine in inset.spines.values(): spine.set_color("#CFD7D9")
            else:
                ax.plot(*points.T,c=BLUE,alpha=.42,lw=1.1)
                pos={"T":(0,.81),"L":(-.92,-.22),"R":(.90,-.22)}[label]
                ax.text(*pos,label,fontsize=15,weight="bold",ha="center")
            ax.scatter(*points.T,s=10,c=BLUE,zorder=4)
        ax.text(.5,.02, f"$k={k:.3f}$",transform=ax.transAxes,ha="center",fontsize=13)
    fig.subplots_adjust(wspace=.08)
    save(fig,"tls_sequence")


def pixel_lookup():
    fig, axes=plt.subplots(1,2,figsize=(10,1.6))
    # 1D affine toy illustrates raster addressing, separately from the fitted 2D warp.
    for i,ax in enumerate(axes):
        ax.set(xlim=(-.7,5.8),ylim=(-.35,1.4)); ax.axis("off")
        ax.plot([0,5],[1,1],color="#BCC8CB",lw=1)
        ax.plot([0,5],[0,0],color="#BCC8CB",lw=1)
        ax.scatter(range(6),np.ones(6),s=33,color=TEAL,zorder=4)
        ax.scatter(range(6),np.zeros(6),s=32,facecolor="white",edgecolor=INK,zorder=4)
        ax.text(-.28,1,"in",ha="right",va="center",fontsize=11)
        ax.text(-.28,0,"out",ha="right",va="center",fontsize=11)
    # A monotone illustrative warp with local contraction and expansion.
    positions=np.array([.05,.44,1.1,2.1,3.9,5.0])
    for x,y in enumerate(np.rint(positions).astype(int)):
        axes[0].annotate("",xy=(y,.05),xytext=(x,.95),arrowprops=dict(arrowstyle="->",color=BLUE,lw=1.5))
    axes[0].scatter([3],[0],s=80,facecolor="none",edgecolor=ORANGE,zorder=5)
    src=np.interp(3,positions,np.arange(6))
    axes[1].annotate("",xy=(src,.98),xytext=(3,.05),arrowprops=dict(arrowstyle="-|>",color=BLUE,lw=2))
    axes[1].plot([3,4],[1,1],color=ORANGE,lw=4,zorder=3)
    for ax,title in zip(axes,["Forward: round the destinations","Backward: look up the source"]):
        ax.set_title(title,fontsize=14,weight="bold")
    save(fig,"pixel_lookup")


if __name__ == "__main__":
    grids()
    rays()
    pixel_lookup()
    estimation()
