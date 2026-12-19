from datetime import timedelta
import random
import pytest
from prod import ProductionLine, recall
from anim import SimulationState, meter, alarm
from producer import samples, BASE
from finish import GOLD


def test_all_bad(monkeypatch):
    monkeypatch.setattr(random, "random", lambda: 0.0)
    line = ProductionLine()
    with pytest.raises(TimeoutError):
        line.run(5, max_attempts=10)
    assert not line.shipped and line.steps == 10
    assert all(q.rejected == 10 for q in line.qc.values())


def test_complete():
    random.seed(42)
    line = ProductionLine(golden=True)
    pens = line.run()
    assert len(pens) == 5 and all(p.is_complete() for p in pens)
    assert all(p.barrel.color == GOLD and p.tip.color != GOLD for p in pens)
    assert len({p.spring.serial for p in pens}) == 5
    assert sum(m.processed for m in line.makers.values()) == 29


def test_recall():
    pen = ProductionLine().run(1)[0]
    t = pen.assembled_at
    dt = timedelta(hours=1)
    assert recall([pen], t, t+dt, "LOT-42") == [pen.serial]
    assert not recall([pen], t-dt, t, "LOT-42")
    assert not recall([pen], t, t+dt, "LOT-43")


def test_age():
    assert ProductionLine(batch_age=30).run(1)
    with pytest.raises(TimeoutError):
        ProductionLine(batch_age=31).run(1, 3)


def test_animation():
    s = SimulationState()
    s.tick()
    snapshot = s.snapshot()
    for _ in range(259):
        s.tick()
    assert snapshot[2]["frame"] == 1 and snapshot[0][0].position == .13
    assert s.counters["shipped"] == 10 and s.counters["rejected"] == 6
    assert not alarm(5) and alarm(6)
    assert meter(4) != meter(5) == meter(6)


def test_pm():
    stream = samples("B", BASE, 17, (1, 3))
    rows = [next(stream) for _ in range(4)]
    assert ["scheduled=true" in r for r in rows] == [False, True, True, False]
    assert all("Scheduled Downtime" in r and "power_kw=0.4" in r for r in rows[1:3])
