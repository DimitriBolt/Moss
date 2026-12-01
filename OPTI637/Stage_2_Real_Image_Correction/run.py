"""Run the PiCam 27 experiments on the four audited JPEGs."""

import argparse
from pathlib import Path

from analyze import analyze
from extract import HERE, PROTOCOL, digest, freeze, read_csv, write_csv
from render import plot_results, render_images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, help="Directory containing the dated subfolders")
    parser.add_argument("--protocol", type=Path, default=PROTOCOL, help="Private frozen extraction settings")
    parser.add_argument("--output", type=Path, default=HERE, help="Parent of results and review_private")
    args = parser.parse_args()
    public = args.output/"results"
    private = args.output/"review_private"
    public.mkdir(parents=True,exist_ok=True)
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    images, protocol = freeze(args.data_root,public,private,args.protocol)
    points, assigned = analyze(public,private,protocol,args.protocol)
    render_images(images,points,assigned,protocol,public,private)
    if set(protocol["sample_ids"]).issubset(assigned):
        plot_results(public,private)
    else:
        print("Partial run. Inspect input_verification.csv and landmark_diagnostics.csv for refusals.")
    files = sorted(path for path in private.rglob("*") if path.is_file()
                   and path.name != "artifact_manifest.csv")
    write_csv(private/"artifact_manifest.csv", [dict(path=str(path.relative_to(private)),
              sha256=digest(path),bytes=path.stat().st_size,classification="restricted review") for path in files])
    audits = read_csv(public/"input_verification.csv")
    print(f"{sum(r['status']=='verified' for r in audits)}/{len(audits)} JPEGs verified, "
          f"{len(points)} usable groups, {len(set(images) & set(assigned))} individual RGB outputs")


if __name__ == "__main__":
    main()
