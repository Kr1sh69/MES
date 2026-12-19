# Golden Pen · 31 production-line exercises

[Course questions](https://advancedprogrammingsrh.github.io/production-line.html) · [Run the project](../README.md) · [Evidence](../evidence/)

## 1 · Back end and front end

**01 · Online store.** The server authenticates the shopper, validates prices against the catalogue and reserves stock. The client renders the cart, collects delivery details and displays the payment result. A customer can edit a displayed total locally, so the server must calculate the amount again before charging.

**02 · Industrial HMI.** On the [BEUMER operator screen, cover photo](https://www.beumergroup.com/app/uploads/2019/03/BEUMER-HMI-EN.pdf#page=1), the machine layout highlights equipment state (status), the green face indicates overall condition (status), the green start button requests motion (control) and the red stop button requests a stop (control). A stop button on a screen alone cannot guarantee an emergency stop.

**03 · Separation.** If the display polls a sensor directly, a frozen window could delay a response. Safety interlocks belong in the controller. Network latency can leave an operator looking at an old value, so the display should show the time of the last valid reading. A separate controller also improves testability because a recorded sensor sequence can drive the same logic without moving the machine.

## 2 · Production logic

**04 · Same code, two seeds.** Both original four-part runs shipped five pens. [Seed 42](../evidence/baseline-42.txt) lost one barrel, two tips and a cap. [Seed 1](../evidence/baseline-1.txt) lost four caps. The total happened to match. A seed changes the sequence of draws, and a failed part adds another draw when the station retries. The old code is in commit 7989c1c.

**05 · Retractable pen.** [The revised model](../prod.py) requires a spring of the correct type. The assembly station waits until every queue has a part. In the [five-part run](../evidence/run-0.05.txt), Make spring processed six and QC spring rejected one.

**06 · Defect experiment.** Five accepted parts are needed per assembly. At 40% defects and 2% final assembly failures, the long-run estimate is 5 ÷ (0.60 × 0.98) = 8.50 manufactured parts per shipment, up from 5.37 at 5%. The measured ratios were 29/5 = 5.8 and [58/5 = 11.6](../evidence/run-0.4.txt). The short second order needed six assemblies and lost fifteen caps alone.

**07 · Failure limit.** [test_all_bad](../tests/test_line.py) replaces random.random with a function that always returns zero. Each step makes at most one attempt per empty station. Ten failed steps raise TimeoutError with zero shipments, even if the first bin never fills.

**08 · List outputs.** An inspection can emit an empty list, one approved part or, in a later batch model, a whole tray. The next station simply iterates. No downstream code has to distinguish None from a single object.

## 3 · Animation

**09 · Rejection.** In [frame 53](../evidence/reject.png) the red tip has dropped below the second belt at QC. The counter reads one. [Open the GIF](../ballpen_production_line.gif).

**10 · Conveyor speed.** [Measured results](../evidence/speed.txt) at 0.13 and 260 frames give 10/260 = 0.0385 shipments per frame. At 0.25 and 150 frames the result is 12/150 = 0.0800. Parts arrive more often and cover more pixels between frames, which makes the inspection harder to follow. Startup time and randomly rejected parts affect these short runs.

**11 · Alarm.** Rejection five keeps the normal heading. Six changes it to red and appends “ - HIGH REJECT RATE”. This is a cumulative threshold. A true rate would need a denominator and time window.

**12 · Buffer.** A green bar grows seven pixels per unit. It turns yellow at five and stays at that height. The number beside it still shows the actual quantity.

**13 · State.** In [anim.py](../anim.py), the driver advances the clock. The renderer only receives a copied snapshot. Saving a frame twice cannot move a part or change a random draw. A Tkinter viewer could read those same snapshots.

## 4 · MES and OEE

**14 · ISA-95.** [OPC Foundation hierarchy](https://reference.opcfoundation.org/specs/OPC-10030/4.2.3). The diagram combines the physical process at level 0 with sensing and actuation at level 1 for a four-tier view.

![Four levels from plant equipment to enterprise planning](../evidence/levels.png)

The work order and genealogy in ballpen_production_line.py represent level 3, while its simulated machines stand in for levels 0–1. The animation displays current equipment states like a level 2 HMI. Grafana serves level 2 monitoring here, and the InfluxDB history also supports level 3 performance analysis. Neither tool schedules enterprise resources.

**15 · Commercial comparison.** [Siemens Opcenter Execution Discrete](https://www.siemens.com/en-us/products/opcenter/execution/discrete/) manages work orders, tracks material genealogy and manages production changes. The nearest equivalents are run(target), tracing a pen to each component serial and lot, and versioning the revised spring and finish specifications in Git. Git does not enforce factory change approvals.

**16 · Recall.** Store each part’s serial, type, lot and batch date. Link the consumed serials to the finished pen serial and UTC assembly time. Convert yesterday’s plant-local 14:00 and 15:00 to UTC. Filter assembly records from the first boundary inclusive to the second exclusive, join to consumed barrels, filter LOT-42 and return distinct pen serials. [recall](../prod.py) demonstrates this in memory. A real line needs persistent records and serials unique across orders.

**17 · Eight-hour shift.** Availability = 435/480 = 90.625%. OEE = 0.90625 × 0.90 × 0.96 = **78.3%**. Performance is lowest. Raising the productive-second completion probability from 0.40 to 0.42 models a 5% relative throughput improvement at fixed rated speed.

## 5 · Grafana and InfluxDB

![Live monitoring with simultaneous A and B producers](../evidence/grafana.png)

**18 · Live run.** InfluxDB 2.7.11 and Grafana 11.6 ran with independent one-second streams. Each started with 900 seconds of simulated history, then continued live. The [frozen query window](../evidence/dashboard.txt) shows a five-second red interval on A from 18:06:56 to 18:07:01 UTC (19:06:56 Berlin). The timeline is dense, so the duration was checked by counting consecutive samples.

**19 · Stress test.** After restarting A, productive/standby/unplanned weights changed from 85/10/5 to 50/20/30 percent. The first 900 generated readings at seed 42 averaged 60.47 °C and 49.49 °C respectively. The model explicitly moves temperature 12% of the way toward 65 °C when running or 35 °C otherwise, plus noise. Longer idle periods therefore cool the machine. Independent random temperatures would hide that effect.

**20 · Pie chart.** A had 432 productive seconds out of 900, or **48%**. The query counts one row per second. The provisioned panel then pivots the counts into separate fields for Grafana.

```flux
from(bucket: "factory")
  |> range(start: -15m)
  |> filter(fn: (r) => r._measurement == "machine" and r.line == "A" and r._field == "state")
  |> duplicate(column: "_value", as: "state")
  |> group(columns: ["state"])
  |> count(column: "_value")
```

**21 · Second line.** [producer_B.py](../producer_B.py) reuses the generator with tag B, seed 17 and baseline weights. Line B had 43 unplanned seconds and its longest stop lasted two seconds. A had 283 and its longest lasted five. The additional motor-power panel distinguishes 3.5 kW under load from 0.4 kW when idle.

**22 · Five-minute OEE.** The fixed query counted 144 productive seconds out of 300. With performance and quality set to one, OEE = **48.0%**. The later screenshot shows 145/300 = 48.33% as the window moved. Record ideal cycle seconds, total completions and accepted parts. Performance is ideal cycle time × completions ÷ running seconds. Quality is accepted ÷ completed. Report undefined ratios when denominators are zero.

## 6 · Maintenance

**23 · Strategies.** Replace a QC filter every 1,000 cycles for preventive maintenance. Schedule bearing service when vibration trends predict a failure for predictive maintenance. Replace a seized feeder motor after it stops for reactive maintenance.

**24 · MES to CMMS.** Send the asset ID, timestamp and cumulative cycle count to the maintenance system. It can open a work order when 1,000 cycles have elapsed since the previous service. Separate write ownership prevents a repair from rewriting production history. A shared physical database is possible with separate schemas and permissions.

**25 · Scheduled work.** A CMMS work order supplies a start and end. With no history, --pm 30 55 sets scheduled=true from elapsed second 30 through 54. With history, offsets start at the first backfilled sample. Exclude an agreed non-production window from planned production time. Count a breakdown or an overrun inside planned production against availability.

**26 · Reliability.** Using [IBM’s repair-time definitions](https://www.ibm.com/think/topics/mttr), 100 running hours, four failures and eight repair hours give MTBF 25 h and MTTR 2 h. Availability is 25/27 = 92.59%. Doubling MTBF to 50 h or halving MTTR to 1 h each gives 96.15%. Prevention can also avoid restart scrap and speed losses, but it does not automatically produce a larger OEE gain.

## 7 · Quality and AI

**27 · Age rule.** With --batch-age, component QC compares the inspection date with the recorded batch date. Day 30 passes and day 31 fails. The alternative rule replaces the component defect flag for this exercise. Final assembly faults remain independent. Link time-stamped vision images, lot IDs, defect labels and reviewed outcomes to validate the age cutoff. Images alone cannot establish manufacture dates.

**28 · Scratches.** Start with several thousand barrel images across lots, including hundreds of verified scratches and clean lookalikes. Include glare, oil, mould seams, different orientations, focus, magnification and faint marks on gold. Reviewers must agree on scratch severity and mark boundaries consistently. Split by lot and collect more examples until recall and false rejects meet agreed limits on unseen batches.

**29 · Cost.** Thirty of 1,000 are rejected. An expected 1.5 good pens are scrapped. That wastes $0.75 of manufacturing cost and forgoes $3.00 of potential sales if demand exists. These are different views of the loss and should not be added. All 30 rejects cost $15 to make. Route borderline images to a second view before scrapping.

**30 · Monthly update.** Store images and predictions with the lot, camera and model version. Have inspectors relabel rejects and a random sample of passes to catch missed defects. Train on older lots and compare against the deployed model on held-out recent lots. Run in shadow mode on the inspection computer, check missed scratches, false rejects and latency, then roll out with a rollback copy.

**31 · Business impact.** At performance 1, baseline OEE is 0.80 × 0.95 = 76%. Raising quality to 98% gives 78.40%. Raising availability to 83% gives 78.85%. Availability wins by 0.45 percentage points at equal cost. Vision can reduce false scrap or detect a misaligned feeder before it jams. Repair cost, demand and the cost of escaped defects can change the financial choice.
