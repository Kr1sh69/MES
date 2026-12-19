"""One machine sample per second. Backfill is simulated time, not measured plant time."""
import argparse
import random
import time
from urllib.request import Request, urlopen
from config import INFLUX_URL, TOKEN_FILE, ORG, BUCKET

STATES = ["Productive", "Standby", "Unscheduled Downtime"]
BASE = [0.85, 0.10, 0.05]
STRESS = [0.50, 0.20, 0.30]


def samples(line, weights, seed, maintenance=None):
    rng = random.Random(seed)
    temp, total, second = 60.0, 0, 0
    while True:
        scheduled = maintenance is not None and maintenance[0] <= second < maintenance[1]
        state = "Scheduled Downtime" if scheduled else rng.choices(STATES, weights=weights)[0]
        running = state == "Productive"
        temp += ( (65 if running else 35) - temp) * 0.12 + rng.uniform(-0.25, 0.25)
        cycle = rng.random() < 0.4
        total += int(running and cycle)
        yield (f'machine,line={line} state="{state}",parts_total={total}i,'
               f'temperature={temp:.2f},scheduled={str(scheduled).lower()},'
               f'power_kw={3.5 if running else 0.4}')
        second += 1


def write(rows):
    token = TOKEN_FILE.read_text().strip()
    req = Request(f"{INFLUX_URL}/api/v2/write?org={ORG}&bucket={BUCKET}&precision=s",
                  data="\n".join(rows).encode(), headers={"Authorization": "Token " + token})
    with urlopen(req, timeout=4) as response:
        assert response.status == 204


def main(line="A"):
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--history", type=int, default=0, choices=range(901), metavar="0..900")
    parser.add_argument("--pm", nargs=2, type=int, metavar=("START", "END"))
    args = parser.parse_args()
    weights = BASE if line == "B" or args.baseline else STRESS
    stream = samples(line, weights, 42 if line == "A" else 17, args.pm)
    now = int(time.time())
    if args.history:
        write([f"{next(stream)} {t}" for t in range(now-args.history, now)])
    while True:
        t = int(time.time())
        row = f"{next(stream)} {t}"
        write([row])
        print(row, flush=True)
        time.sleep(max(0, t + 1 - time.time()))


if __name__ == "__main__":
    main()
