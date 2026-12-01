"""Compact plots built solely from computed experiment records."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLORS = {-.2: "#762a83", -.1: "#2166ac", -.05: "#4393c3", 0: "#4d4d4d",
          .05: "#b35806", .1: "#b2182b", .2: "#67001f"}


def finish(fig, directory, name):
    fig.savefig(directory / f"{name}.png", dpi=144, facecolor="white")
    plt.close(fig)


def make_figures(directory, trials, aggregates, profiles, residuals, previews, replicates):
    fig, axes = plt.subplots(2, 4, figsize=(11, 4.6), layout="constrained")
    labels = ("Original", "Distorted", "Estimated correction", "Oracle correction")
    for row, (case, (k, k_hat, arrays)) in zip(axes, previews.items(), strict=True):
        for ax, label, data in zip(row, labels, arrays.values(), strict=True):
            ax.imshow(data, cmap="gray", vmin=0, vmax=1, interpolation="nearest")
            ax.set(xticks=[], yticks=[], title=label)
        row[0].set_ylabel(f"{case.capitalize()}\n$k={k:+.2f}$")
        row[2].set_title(f"Estimated correction ($\\hat k={k_hat:+.5f}$)")
    finish(fig, directory, "raster_comparison")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.7), layout="constrained")
    ideal = [t for t in trials if t["experiment"] == "A"]
    axes[0].plot([-.21, .21], [-.21, .21], color="0.7", label="Identity")
    axes[0].scatter([t["k_true"] for t in ideal], [t["k_hat"] for t in ideal],
                    color="#2166ac", label="Noiseless estimate", s=20)
    axes[0].set(xlabel="True k (dimensionless)", ylabel="Estimated k (dimensionless)")
    axes[0].legend(fontsize="small")
    noise = [x for x in aggregates if x["experiment"] == "B" and x["sigma_px"] > 0]
    for k, color in COLORS.items():
        rows = sorted([x for x in noise if x["k_true"] == k], key=lambda x: x["sigma_px"])
        x = [r["sigma_px"] for r in rows]
        axes[1].plot(x, [r["q50"]-k for r in rows], "o-", color=color, label=f"{k:+g}",
                     markersize=3, linewidth=1)
        axes[1].fill_between(x, [r["q05"]-k for r in rows], [r["q95"]-k for r in rows],
                             color=color, alpha=.12)
    axes[1].axhline(0, color="0.7", linewidth=1)
    axes[1].set(xlabel="Localization noise SD (native px)", ylabel="Estimated k − true k",
                title=f"Median and 5–95% range, n={replicates} per setting")
    axes[1].legend(title="True k", ncol=2, fontsize="x-small")
    finish(fig, directory, "coefficient_and_noise")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.7), layout="constrained")
    rows = sorted([r for r in aggregates if r["experiment"] == "B" and r["k_true"] == -.1],
                  key=lambda r: r["sigma_px"])
    x = [r["sigma_px"] for r in rows]
    for ax, metric, label in zip(axes, ("coord", "line"),
                                 ("Coordinate RMSE (native px)", "Straightness RMSE (native px)"),
                                 strict=True):
        for group, color in (("training", "#2166ac"), ("held_out", "#b2182b")):
            group_label = group.replace("_", " ").capitalize()
            ax.plot(x, [r[f"{group}_before_{metric}_rmse_px_median"] for r in rows],
                    "--", color=color, label=f"{group_label} before")
            prefix = f"{group}_estimated_{metric}_rmse_px"
            ax.plot(x, [r[f"{prefix}_q50"] for r in rows], "o-", color=color,
                    label=f"{group_label} corrected", markersize=3)
            ax.fill_between(x, [r[f"{prefix}_q05"] for r in rows],
                            [r[f"{prefix}_q95"] for r in rows], color=color, alpha=.16)
        ax.set(xlabel="Localization noise SD (native px)", ylabel=label)
    axes[0].legend(fontsize="small")
    fig.suptitle(f"Barrel k = −0.1; medians and corrected 5–95% range (n={replicates}, except noiseless)")
    finish(fig, directory, "geometric_metrics")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.7), layout="constrained", sharey=True)
    for ax, sigma in zip(axes, (0, 5), strict=True):
        for name, color in zip(("TLR", "short", "inner", "radial"),
                               ("#2166ac", "#b35806", "#b2182b", "#555555"), strict=True):
            trial = next(r for r in trials if r.get("configuration") == name
                         and r["k_true"] == -.1 and r["sigma_px"] == sigma and r["replicate"] == 0)
            grid = [r for r in profiles if r["case_id"] == trial["case_id"]]
            ax.plot([r["k"] for r in grid], [r["q"] for r in grid], color=color, label=name)
        ax.axvline(-.1, color="0.7", linestyle="--")
        ax.set(xlabel="Candidate k (dimensionless)", title=f"Localization noise SD = {sigma} native px",
               yscale="symlog", ylim=(-1e-14, .1))
        ax.set_yscale("symlog", linthresh=1e-12)
    axes[0].set_ylabel("Q(k) (normalized distance squared)")
    axes[1].legend()
    finish(fig, directory, "identifiability_profiles")

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), layout="constrained")
    for k in (-.1, .1):
        for axis, style in (("x", "o-"), ("y", "s--")):
            rows = [r for r in trials if r["experiment"] == "D" and r["k_true"] == k
                    and r["center_axis"] in (axis, "none")]
            for ax, key in zip(axes, ("delta_k", "held_out_estimated_coord_rmse_px",
                                     "held_out_estimated_line_rmse_px"), strict=True):
                ax.plot([r["center_percent"] for r in rows], [r[key] for r in rows], style,
                        color=COLORS[k], label=f"{k:+g}, {axis} offset", markersize=4)
    for ax, label in zip(axes, ("Coefficient error", "Held-out coordinate RMSE (native px)",
                               "Held-out straightness RMSE (native px)"), strict=True):
        ax.set(xlabel="Center shift (% of width or height)", ylabel=label)
    axes[0].legend(fontsize="small")
    finish(fig, directory, "center_sensitivity")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.9), layout="constrained")
    cases = [r for r in trials if r["experiment"] == "E" and abs(r["reference_division_k"]) > .1]
    for ax, case in zip(axes, cases, strict=True):
        subset = [r for r in residuals if r["case_id"] == case["case_id"]]
        for group, names, color in (("Training", ("T", "L", "R"), "#2166ac"),
                                     ("Held out", ("H1", "H2"), "#b2182b")):
            rows = [r for r in subset if r["line"] in names][::6]
            vectors = [[r[key] for r in rows] for key in
                       ("x_true_px", "y_true_px", "dx_px", "dy_px")]
            ax.quiver(*vectors, color=color, angles="xy", scale_units="xy", scale=1/30,
                      width=.003, label=group)
        ax.set(xlim=(0, 4055), ylim=(3039, 0), aspect="equal", xlabel="Native x (px)",
               title=f"Matched shift {case['reference_displacement_px']:+.1f} px")
    axes[0].set_ylabel("Native y (px)")
    axes[1].legend(fontsize="small")
    fig.suptitle("Polynomial mismatch: coordinate error vectors shown at 30×")
    finish(fig, directory, "model_mismatch")
