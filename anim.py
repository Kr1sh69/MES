"""Conveyor animation. Distances are in station units, time in frames."""
import argparse
import random
from collections import Counter
from dataclasses import dataclass, replace
from PIL import Image, ImageDraw, ImageFont
from prod import COMPONENT_NAMES
from finish import finish

SPEED, TOTAL_FRAMES = 0.13, 260


@dataclass
class Item:
    lane: int
    position: float
    bad: bool
    fall: int = 0


class SimulationState:
    def __init__(self, speed=SPEED, seed=42, rate=.05):
        self.items = []
        self.bins = [0] * len(COMPONENT_NAMES)
        self.counters = Counter(shipped=0, rejected=0, frame=0)
        self.rng = random.Random(seed)
        self.speed, self.rate, self.distance = speed, rate, 2

    def tick(self):
        self.counters["frame"] += 1
        if self.distance >= 2:
            self.distance -= 2
            for lane in range(len(self.bins)):
                self.items.append(Item(lane, 0, self.rng.random() < self.rate))
        self.distance += self.speed
        remaining = []
        for part in self.items:
            if part.fall:
                part.fall += 4
                if part.fall < 32:
                    remaining.append(part)
                continue
            part.position += self.speed
            if part.bad and part.position >= 6:
                part.position, part.fall = 6, 1
                self.counters["rejected"] += 1
            if part.position >= 10:
                self.bins[part.lane] += 1
            else:
                remaining.append(part)
        self.items = remaining
        if all(self.bins):
            self.bins = [n-1 for n in self.bins]
            self.counters["shipped"] += 1

    def snapshot(self):
        # A browser or Tk renderer can consume the same copies without
        # changing the clock, the random sequence or the station logic.
        return tuple(map(replace, self.items)), tuple(self.bins), dict(self.counters)


def alarm(rejected):
    return rejected > 5


def meter(n):
    return min(n, 5) * 7, "#ffcf49" if n >= 5 else "#4ac99f"


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def render(snapshot):
    items, bins, counts = snapshot
    image = Image.new("RGB", (800, 415), "#102338")
    draw = ImageDraw.Draw(image)
    def text(x, y, msg, color="white", size=15):
        draw.text((x, y), msg, font=font(size), fill=color)
    high = alarm(counts["rejected"])
    text(22, 14, "GOLDEN PEN" + (" - HIGH REJECT RATE" if high else ""),
         "#ff5757" if high else "white", 21)
    text(22, 51, f'Frame {counts["frame"]:03}      Shipped {counts["shipped"]}      Rejected {counts["rejected"]}')
    text(460, 51, "QC")
    text(694, 51, "Buffer")
    for i, name in enumerate(COMPONENT_NAMES):
        y = 104 + i * 60
        text(22, y-10, name.title())
        draw.rectangle((132, y-11, 692, y+11), "#263e56")
        draw.line((471, y-18, 471, y+18), "#a7bfd1", 2)
        height, color = meter(bins[i])
        draw.rectangle((713, y-19, 727, y+16), "#39556c")
        if height:
            draw.rectangle((713, y+16-height, 727, y+16), color)
        text(741, y-10, str(bins[i]))
    for part in items:
        x = int(141 + part.position*55)
        y = 104 + 60*part.lane + part.fall
        color = "#ff5757" if part.fall else finish(COMPONENT_NAMES[part.lane], True)
        draw.rounded_rectangle((x-9, y-6, x+9, y+6), 4, color)
    return image


def frames(state, count):
    for _ in range(count):
        state.tick()
        yield render(state.snapshot())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--speed", type=float, default=SPEED)
    parser.add_argument("--frames", type=int, default=TOTAL_FRAMES)
    parser.add_argument("--output", default="ballpen_production_line.gif")
    args = parser.parse_args()
    state = SimulationState(args.speed)
    stream = frames(state, args.frames)
    next(stream).save(args.output, save_all=True, append_images=stream, duration=70, loop=0)
    print(state.counters, "shipped/frame", state.counters["shipped"]/args.frames)


if __name__ == "__main__":
    main()
