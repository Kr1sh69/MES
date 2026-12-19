"""FIFO work order. Each step attempts one part per empty bin."""
import argparse
import random
from collections import deque
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from finish import finish

COMPONENT_NAMES = ("barrel", "tip", "cartridge", "cap", "spring")


@dataclass(frozen=True)
class Component:
    name: str
    serial: str
    lot: str
    batch_date: date
    color: str
    defective: bool = False


@dataclass(frozen=True)
class BallPen:
    serial: str
    assembled_at: datetime
    barrel: Component
    tip: Component
    cartridge: Component
    cap: Component
    spring: Component
    defective: bool = False

    def is_complete(self):
        return all(getattr(self, n) and getattr(self, n).name == n for n in COMPONENT_NAMES)


class Station:
    def __init__(self, name):
        self.name = name
        self.processed = self.rejected = 0

    def process(self, item):
        # Lists handle zero, one or multiple outputs (such as a tray of parts)
        # without requiring the next station to special-case None or batches.
        raise NotImplementedError


class Maker(Station):
    def __init__(self, name, rate, golden):
        super().__init__("Make " + name)
        self.kind, self.defect_rate, self.golden = name, rate, golden

    def process(self, batch):
        self.processed += 1
        lot, day = batch
        return [Component(self.kind, f"{self.kind}-{self.processed}", lot, day,
                          finish(self.kind, self.golden), random.random() < self.defect_rate)]


class QualityControl(Station):
    def __init__(self, name, inspection_day=None):
        super().__init__(name)
        self.inspection_day = inspection_day

    def process(self, item):
        self.processed += 1
        if self.inspection_day is not None:
            bad = (self.inspection_day - item.batch_date).days > 30
        else:
            bad = item.defective
        if bad:
            self.rejected += 1
            return []
        return [item]


class Assembly(Station):
    def process(self, bins):
        if not all(bins[n] for n in COMPONENT_NAMES):
            return []
        self.processed += 1
        pen = BallPen(f"P-{self.processed:05}", datetime.now(timezone.utc),
                      **{n: bins[n].popleft() for n in COMPONENT_NAMES},
                      defective=random.random() < 0.02)
        assert pen.is_complete()
        return [pen]


class Packaging(Station):
    def process(self, pen):
        self.processed += 1
        return [pen]


class ProductionLine:
    def __init__(self, rate=0.05, golden=False, batch_age=None):
        if not 0 <= rate <= 1 or (batch_age is not None and batch_age < 0):
            raise ValueError("Check rate and batch age")
        today = date.today()
        self.batch = ("LOT-42", today - timedelta(days=batch_age or 0))
        self.makers = {n: Maker(n, rate, golden) for n in COMPONENT_NAMES}
        self.qc = {n: QualityControl("QC " + n, today if batch_age is not None else None)
                   for n in COMPONENT_NAMES}
        self.bins = {n: deque() for n in COMPONENT_NAMES}
        self.assembly = Assembly("Assembly")
        self.final = QualityControl("Final QC")
        self.pack = Packaging("Packaging")
        self.shipped = []
        self.steps = 0

    def step(self):
        self.steps += 1
        for n, maker in self.makers.items():
            if not self.bins[n]:
                for part in maker.process(self.batch):
                    self.bins[n].extend(self.qc[n].process(part))
        for pen in self.assembly.process(self.bins):
            for good in self.final.process(pen):
                self.shipped.extend(self.pack.process(good))

    def run(self, target=5, max_attempts=1000):
        for _ in range(max_attempts):
            if len(self.shipped) >= target:
                break
            self.step()
        if len(self.shipped) < target:
            raise TimeoutError("Work order incomplete at attempt limit")
        return self.shipped

    def report(self):
        for station in [*self.makers.values(), *self.qc.values(), self.assembly, self.final, self.pack]:
            print(f"{station.name:18} processed={station.processed} rejected={station.rejected}")
        print("Shipped pens:", len(self.shipped))
        if self.shipped:
            print("Components per shipment:", sum(m.processed for m in self.makers.values()) / len(self.shipped))
            print("Barrel finish:", self.shipped[0].barrel.color)


def recall(pens, start, end, lot):
    return [p.serial for p in pens if start <= p.assembled_at < end and p.barrel.lot == lot]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--target", type=int, default=5)
    parser.add_argument("--rate", type=float, default=0.05)
    parser.add_argument("--golden", action="store_true")
    parser.add_argument("--batch-age", type=int)
    args = parser.parse_args()
    random.seed(args.seed)
    line = ProductionLine(args.rate, args.golden, args.batch_age)
    try:
        line.run(args.target)
    finally:
        line.report()


if __name__ == "__main__":
    main()
