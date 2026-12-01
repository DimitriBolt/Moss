"""Native-grid RGB resampling and local image diagnostics."""

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from analyze import FRAME, corrected_points, signed_tls
from extract import read_csv, write_csv
from src.geometry import distort_with_mask
from src.rasters import bilinear


def remap_rgb(source, k):
    output = np.zeros_like(source)
    valid = np.empty(source.shape[:2], bool)
    if source.shape != (FRAME.height, FRAME.width, 3) or source.dtype != np.uint8:
        raise ValueError("Expected the verified 8-bit native RGB frame")
    for start in range(0, FRAME.height, 128):
        stop = min(start + 128, FRAME.height)
        x, y = np.meshgrid(np.arange(FRAME.width), np.arange(start, stop))
        coords = FRAME.normalize(np.stack([x, y], axis=-1))
        mapped, domain = distort_with_mask(coords, k)
        pixels = FRAME.pixels(mapped)
        rounded = np.rint(pixels)
        pixels = np.where(np.abs(pixels-rounded) <= 8*np.spacing(FRAME.width), rounded, pixels)
        footprint = domain & FRAME.contains(pixels)
        for channel in range(3):
            values, mask = bilinear(source[..., channel], pixels, footprint)
            output[start:stop, :, channel] = np.rint(np.where(mask, values, 0)).astype(np.uint8)
            if not np.array_equal(mask, footprint):
                raise RuntimeError("Unexpected non-finite RGB footprint")
        valid[start:stop] = footprint
    return output, valid


def scale_snapshot(ax, pixels, limits):
    ax.imshow(pixels, interpolation="nearest")
    xmin, xmax, ymin, ymax = limits
    ax.set(xlim=(xmin, xmax), ylim=(ymax, ymin))
    ax.add_patch(Rectangle((-0.5,-0.5), FRAME.width, FRAME.height, fill=False,
                           edgecolor="#f49b29", linewidth=0.8, linestyle="--"))
    ax.tick_params(labelsize=7)


def overlay(ax, pts, line_id):
    _, tls = signed_tls(pts, line_id)
    ends = np.argmin(tls[:, 0 if line_id == "T" else 1]), np.argmax(tls[:, 0 if line_id == "T" else 1])
    ax.plot(tls[list(ends),0], tls[list(ends),1], "-", lw=1, color="#ec3369")
    ax.scatter(*pts.T, s=5, color="#25d9ff", edgecolor="#12202c", linewidth=0.2, zorder=3)


def image_diagnostics(before, after, sample, groups, k, protocol, private):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    limits = (-0.5, FRAME.width-0.5, -0.5, FRAME.height-0.5)
    for ax, image, title in zip(axes, (before, after), ("Before", "After"), strict=True):
        scale_snapshot(ax, image, limits)
        ax.set(title=title, xlabel="x (native px)", ylabel="y (native px)")
    fig.suptitle(f"{sample}  ·  fixed native canvas  ·  k = {k:.6f}")
    fig.savefig(private/f"{sample}_full.jpg", dpi=145)
    plt.close(fig)

    fig, axes = plt.subplots(3, 2, figsize=(12, 13), layout="constrained")
    for (line, config), (left, right) in zip(protocol["landmarks"].items(), axes, strict=True):
        pts = groups.get((sample, line))
        if pts is None:
            left.set(title=f"{line} unavailable")
            right.set_visible(False)
            continue
        corrected = corrected_points(pts, k)
        corners = np.vstack([pts, corrected])
        x0, y0 = corners.min(axis=0) - 18
        x1, y1 = corners.max(axis=0) + 18
        bounds = x0,x1,y0,y1
        for ax, image, coordinates, label in ((left,before,pts,"before"),(right,after,corrected,"after")):
            scale_snapshot(ax, image, bounds)
            overlay(ax, coordinates, line)
            ax.set(title=f"{line} {label}", xlabel="x (native px)", ylabel="y (native px)")
        rx0, rx1, ry0, ry1 = config["roi"]
        left.add_patch(Rectangle((rx0,ry0),rx1-rx0,ry1-ry0,fill=False,color="white",lw=.65))
        guide = np.array(config["guide"])
        for begin, end, _ in config["exclusions"]:
            mid = (begin+end)/2
            v = np.interp(mid, guide[:,0],guide[:,1]) + np.interp(
                mid,guide[[0,-1],0],config["end_offsets"][sample])
            radius = config.get("half_width",protocol["profiles"]["rail_to_guide_half_width"])
            patch = (begin,v-radius,end-begin,2*radius) if line=="T" else (v-radius,begin,2*radius,end-begin)
            left.add_patch(Rectangle(patch[:2], *patch[2:], color="#f5ba1c", alpha=.42))
    fig.suptitle(f"{sample}  ·  sample points and TLS lines  ·  dashed border marks fixed canvas")
    fig.savefig(private/f"{sample}_landmarks.jpg", dpi=170)
    plt.close(fig)


def render_images(images, groups, assigned, protocol, public, private, diagnostics=True):
    rows, visibility = [], []
    (private/"rgb").mkdir(exist_ok=True)
    (private/"diagnostics").mkdir(exist_ok=True)
    for sample, rgb in images.items():
        if "all-dates" in assigned:
            pooled, pooled_mask = remap_rgb(rgb, assigned["all-dates"])
            Image.fromarray(pooled).save(private/"rgb"/f"{sample}_pooled.png", compress_level=2)
            Image.fromarray(pooled_mask.astype(np.uint8)*255).save(private/"rgb"/f"{sample}_pooled_mask.png")
        identity, identity_mask = remap_rgb(rgb, 0)
        same_pixels = np.array_equal(identity, rgb)
        coord_probe = np.array([[0,0], [4055,3039], [1000.125,2080.375], FRAME.origin])
        identity_coordinate_error = float(np.max(np.abs(corrected_points(coord_probe,0)-coord_probe)))
        if identity_coordinate_error > 1e-10 or not (same_pixels and identity_mask.all()):
            raise RuntimeError(f"Identity verification failed on {sample}")
        if sample not in assigned:
            continue
        corrected, valid = remap_rgb(rgb, assigned[sample])
        # Determine how much of the source grid maps inside the fixed output rectangle.
        source_inside = 0
        for start in range(0, FRAME.height, 128):
            row, col = np.mgrid[start:min(FRAME.height,start+128), :FRAME.width]
            grid = np.stack([col,row],axis=-1)
            source_inside += int(FRAME.contains(corrected_points(grid.reshape(-1,2), assigned[sample])).sum())
        Image.fromarray(corrected).save(private/"rgb"/f"{sample}_corrected.png", compress_level=2)
        Image.fromarray(valid.astype(np.uint8)*255).save(private/"rgb"/f"{sample}_valid_mask.png")
        rows.append(dict(image_id=sample, k=assigned[sample], width=FRAME.width, height=FRAME.height,
                         center="geometric", pooled_k=assigned.get("all-dates",""),
                         pooled_valid_fraction=pooled_mask.mean() if "all-dates" in assigned else "",
                         identity_same_rgb=same_pixels, identity_valid_pixels=int(identity_mask.sum()),
                         identity_coordinate_probe_max_error_px=identity_coordinate_error, output_pixels=valid.size,
                         corrected_valid_pixels=int(valid.sum()), corrected_valid_fraction=valid.mean(),
                         source_grid_centers_inside_output=source_inside,
                         source_grid_centers_inside_fraction=source_inside/valid.size))
        for (image_id, line), points in groups.items():
            if image_id == sample:
                corrected_xy = corrected_points(points, assigned[sample])
                n_inside = int(FRAME.contains(corrected_xy).sum())
                visibility.append(dict(image_id=sample,line_id=line,points=len(points),
                                       corrected_inside_output=n_inside,corrected_outside_output=len(points)-n_inside))
        if diagnostics:
            image_diagnostics(rgb,corrected,sample,groups,assigned[sample],protocol,private/"diagnostics")
    if rows:
        write_csv(public/"raster_metrics.csv",rows)
        write_csv(public/"landmark_visibility.csv",visibility)


def plot_results(public, private):
    fits = read_csv(public/"fit_summary.csv")
    profiles = read_csv(public/"objective_profiles.csv.gz")
    sensitivity = read_csv(public/"sensitivity.csv")
    results = {r["fit_id"]: r for r in fits}
    groups = ("P01","P02","P03","P04","all-dates")
    colors = plt.get_cmap("tab10")
    fig, axes = plt.subplots(2,2,figsize=(10,7),layout="constrained")
    for col, key in enumerate(("q","q_shape")):
        for i, label in enumerate(groups):
            selected = [r for r in profiles if r["fit_id"] == label]
            fit = results[label]
            v = np.array([float(r[key])/int(fit["n_train"]) for r in selected])
            k = np.array([float(r["k"]) for r in selected])
            estimate = float(fit["k" if key=="q" else "k_shape"])
            minimum = float(fit["q_min" if key=="q" else "q_shape_min"])/int(fit["n_train"])
            axes[0,col].plot(k,v,label=label,c=colors(i),lw=1.2)
            axes[1,col].plot(k,v-minimum,c=colors(i),lw=1.2)
            axes[1,col].scatter(estimate,0,color=colors(i),s=14)
        axes[0,col].set(ylabel=f"{key} per group",xlabel="k")
        axes[1,col].set(xlim=(-.185,-.135),ylabel=f"{key} above minimum per group",xlabel="k")
        for ax in axes[:,col]:
            ax.grid(alpha=.25)
    axes[0,0].legend(ncols=2,fontsize=8)
    fig.savefig(public/"objective_profiles.png",dpi=155)
    plt.close(fig)

    fig, axes = plt.subplots(1,2,figsize=(11,4.2),layout="constrained",sharey=True)
    for ax, kind in zip(axes,("center","point_subset"),strict=True):
        choices = list(dict.fromkeys(r["variant"] for r in sensitivity if r["kind"]==kind))
        for i,label in enumerate(groups):
            sel = {r["variant"]:float(r["dk"]) for r in sensitivity
                   if r["kind"]==kind and r["fit_id"]==label and r["status"]=="fit_ok"}
            ax.scatter(np.arange(len(choices))+(i-2)*.11,[sel.get(v,np.nan) for v in choices],
                       color=colors(i),s=20,label=label)
        ax.axhline(0,lw=.7,c="black")
        ax.set_xticks(np.arange(len(choices)), [v.replace("_"," ") for v in choices], rotation=37, ha="right")
        ax.grid(axis="y",alpha=.3)
    axes[0].set(title="Center shifts",ylabel="Change in fitted k")
    axes[1].set(title="Fixed point subsets")
    axes[1].legend(fontsize=8)
    fig.savefig(public/"sensitivity.png",dpi=155)
    plt.close(fig)

    metrics = read_csv(public/"line_metrics.csv")
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    for i,label in enumerate(groups):
        value = float(results[label]["k"])
        shape = float(results[label]["k_shape"])
        axes[0,0].scatter(i,value,c="#1f58a1",label="Q" if i==0 else None)
        axes[0,0].scatter(i,shape,c="#cc4e29",label="Shape" if i==0 else None)
    axes[0,0].set(xticks=range(len(groups)),xticklabels=groups,ylabel="k",title="Individual and pooled fits")
    axes[0,0].legend(fontsize=8)
    for ax, experiment, title, role in (
        (axes[0,1],"R2","Individual fits by landmark","train"),
        (axes[1,0],"R3","Held-out landmark","held_out"),
        (axes[1,1],"R4","Held-out date","held_out"),
    ):
        selected = [r for r in metrics if r["experiment"]==experiment and r["role"]==role
                    and (r["line_id"]=="aggregate") == (experiment=="R4")]
        x = np.arange(len(selected))
        for key, name, color, offset in (
            ("rmse_before_px","Identity","#89a8c6",-0.18),("rmse_after_px","Corrected","#267a6a",0.18)
        ):
            ax.bar(x+offset, [float(r[key]) for r in selected],width=.36,label=name,color=color)
        labels = [r["fit_id"].removeprefix("hold-") if experiment=="R4"
                  else f"{r['image_id']} {r['line_id']}" for r in selected]
        ax.set(xticks=x,xticklabels=labels,ylabel="RMSE (native px)",title=title)
        ax.tick_params(axis="x",rotation=45,labelsize=7)
        ax.legend(fontsize=8)
        ax.grid(axis="y",alpha=.22)
    fig.savefig(public/"validation.png",dpi=155)
    plt.close(fig)

    rows = read_csv(private/"signed_residuals.csv")
    fig, axes = plt.subplots(4,3,figsize=(12,9),layout="constrained")
    for i,sample in enumerate(groups[:-1]):
        for j,line in enumerate("TLR"):
            ax = axes[i,j]
            selected = [r for r in rows if r["image_id"]==sample and r["line_id"]==line]
            u = [float(r["longitudinal_px"]) for r in selected]
            for key,label,c in (("before_px","Identity","#1f58a1"),("after_px","Individual k","#cc4e29")):
                ax.scatter(u,[float(r[key]) for r in selected],s=6,label=label,c=c)
            ax.set(title=f"{sample} {line}",ylabel="Signed residual (px)",xlabel="Source coordinate (px)")
            ax.axhline(0,c="black",lw=.5)
    axes[0,0].legend(fontsize=7)
    fig.savefig(private/"diagnostics"/"signed_tls_residuals.png",dpi=160)
    plt.close(fig)
