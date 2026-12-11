"""Account for every movement request on paired optical routes, including admission at entry."""
from lab14 import *


def audit(arm, label):
    meta, _, frames = read(RESULTS / arm / label)
    rows = frames[meta["prepare"]:]
    started = False
    first_visible = None
    covered = []
    first_holds = []
    moving_holds = []
    closed = []
    for row in rows:
        if row["screen"] & 1:
            if first_visible is not None:
                closed.append(row["k"])
            continue
        if first_visible is None:
            first_visible = row["k"]
        if row["asked"] > 0 and not row["moved"]:
            target = moving_holds if started else first_holds
            target.append([row[k] for k in ("k", "reason", "legs", "asked", "px", "pz")])
        if row["moved"]:
            covered.append((row["moved"], row["dt"]))
            started = True
    rates = [distance / dt for distance, dt in covered if dt > 0]
    return dict(firstVisible=first_visible, initialHolds=first_holds, subsequentHolds=moving_holds,
                firstHolds=len(first_holds), movingHolds=len(moving_holds), panelAfterReveal=len(closed),
                metres=sum(distance for distance, _ in covered), movingUpdates=len(rates),
                medianSpeed=float(np.median(rates)) if rates else None, maxSpeed=max(rates, default=None))


def main():
    timings = RESULTS / "timing14"
    runs, comparisons = {}, {}
    for control, final in (("A13", "B14"), ("terrainA", "terrainB"), ("A13x", "B14x"),
                           ("A13x", "repairX"), ("interiorA", "repairX"), ("repairX", "finalX"),
                           ("B14", "finalLive"), ("eastReturnA", "eastReturnB")):
        labels = {p.stem for p in (timings / control).glob("*.json")} & {p.stem for p in (timings / final).glob("*.json")}
        for label in sorted(labels):
            if "-film" in label or "-w_" in label:
                continue
            values = []
            for arm in (control, final):
                key = arm + "/" + label
                if key not in runs:
                    runs[key] = audit(arm, label)
                values.append(runs[key])
            left, right = values
            comparisons[control + "/" + final + "/" + label] = dict(
                controlFirstHolds=left["firstHolds"], finalFirstHolds=right["firstHolds"],
                controlMovingHolds=left["movingHolds"], finalMovingHolds=right["movingHolds"],
                forced=label.startswith(("pressure", "fault")), distanceDelta=right["metres"]-left["metres"])
    save(RESULTS / "travel14.json", dict(runs=runs, comparisons=comparisons))


if __name__ == "__main__":
    main()
