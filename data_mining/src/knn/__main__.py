"""Run the KNN experiment into the workspace's local deliverables folder."""

import argparse

from data_mining.src.knn.experiment import ROOT, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    workspace = ROOT.resolve()
    output = workspace / "deliverables" / "knn"
    if not output.resolve().is_relative_to(workspace):
        parser.error("deliverables/knn must resolve inside the workspace")
    run(output)


if __name__ == "__main__":
    main()
