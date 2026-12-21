# What the experiments show

## Signals and emergency travel

The [full study](data/report.json) compares 24 pairs of five-minute runs. Eight seeded demand files (301–308) feed three comparisons each. Each pair shares an arrival schedule, a lane obstruction starting at minute one and a scheduled ambulance at second 80. All arrivals are synthetic. No city timing plan was calibrated from these results.

The table shows the candidate minus fixed timing with the same routing policy. Times are seconds. The intervals are 95% percentile intervals from 2,000 resamples of the eight paired differences. Eight seeds give limited precision.

| Policy and route | Bus time loss | Ambulance time | Completed trips | Side-street p95 wait |
| --- | --- | --- | --- | --- |
| Priority, fixed route | −16.08 [−22.51, −9.58] | −9.50 [−17.00, −1.50] | −3.62 [−6.25, −1.00] | +0.12 [−2.25, 2.12] |
| Priority, adaptive route | −16.25 [−21.94, −10.62] | −20.50 [−29.00, −10.25] | −5.38 [−7.75, −3.25] | −1.75 [−5.12, 1.75] |
| Pressure, adaptive route | −6.45 [−14.48, 0.55] | +17.50 [3.12, 33.38] | −11.25 [−16.25, −7.00] | −15.25 [−16.62, −13.62] |

With adaptive routing the priority policy shortened ambulance trips, but also left four more scheduled vehicles outside the network and 1.38 more moving or waiting within it on average. The experiment does not establish a throughput gain. Emergency rerouting can itself make journeys longer. Analyse actual arrivals before choosing a deployment policy.

Bus and mean loss use the last observed SUMO time loss of each inserted vehicle, including vehicles still present at the cutoff. Wait counts seconds below 0.1 m/s on trips originating on a side street, including zeros. It excludes uninserted trips. Ambulance time starts at scheduled departure and requires both vehicles to finish. The obstruction is excluded from demand. Fixed-time phases give 31 and 19 seconds of green per minute. The bounded pressure heuristic subtracts stopped downstream vehicles from upstream demand by direction. It is a simplified baseline inspired by [RESCO](https://github.com/Pi-Star-Lab/RESCO). Priority adds requests from nearby buses and ambulances. Vehicle class for the ambulance is passenger, with no [blue-light privileges](https://sumo.dlr.de/docs/Simulation/Emergency.html).

## Forecasts

[Queue model and errors](data/forecast.json) use 21 independent 22-minute simulations. Training uses 60%, 100% and 130% demand, validation uses 85% and 115%, and the final test uses 90% and 120%. Each level includes three policies. Features are the latest queue, trailing 30-second average, demand, junction and fixed timing indicator. A shallow regression tree beats carrying the last count forward on validation at both horizons. Mean absolute errors on test, in vehicles per junction, were 5.099 versus 5.481 at five minutes and 4.907 versus 5.798 at fifteen. Samples within each simulation overlap. The evaluation covers a narrow synthetic demand distribution.

## Bengaluru detection check

[Akash Sharma et al., BMD-45, CVPR Findings 2026](https://huggingface.co/datasets/iisc-aim/BMD-45) is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). From its validation partition, Python random seed 42 selected 24 files from the sorted PNG paths. See the [sample manifest](data/bmd-sample.json) and [aggregate results](data/bmd-results.json). The derived measurements use [OpenCV Zoo YOLOX](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox), a general COCO detector without local fine-tuning. Raw photographs and weights stay outside Git.

| Mapped class | Labels | Detections | Matches | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Car | 47 | 74 | 40 | 54.1% | 85.1% |
| Bus and minibus | 18 | 15 | 9 | 60.0% | 50.0% |
| Truck | 10 | 26 | 3 | 11.5% | 30.0% |
| Bicycle | 2 | 3 | 0 | 0% | 0% |
| Motorised two-wheeler | 66 | 24 | 16 | 66.7% | 24.2% |

Boxes use a 0.35 score cutoff, 0.5 suppression threshold and one-to-one matching at 0.5 intersection over union. Car includes hatchback, sedan, SUV and MUV. Other unmapped reference classes are omitted. Differences in class definitions can produce false positives. The sample is small and has no camera-level independence guarantee. Detection misses half the labelled buses. It cannot justify enforcement or plate recognition claims.

The separate review exercise uses generated clips with a fixed camera and five-character fictional plates. Its tracker associates coloured shapes by proximity and plate, rejects bus-shaped objects and requires 14 consecutive samples at 5 fps. Glyph correlation is a template match score. Real footage, occlusion, camera motion and calibration changes need separate evaluation.

## Camera stress tests

[Before adjustment](data/camera-baseline.json) and [after adjustment](data/camera-study.json) on the same generated clips. For each condition, ten fictional identifiers produce ten sustained violations, ten sustained violations without a visible identifier, ten crossings and ten brief stops. The missing-identifier clips repeat the same scene. These are development checks with one camera geometry and correlated examples.

| Condition | Events detected before | Events detected after | Exact plates after | Missing plates kept unresolved after |
|---|---:|---:|---:|---:|
| Original | 20/20 | 20/20 | 10/10 | 10/10 |
| 65% brightness | 0/20 | 20/20 | 10/10 | 10/10 |
| Alternating horizontal shift of 12 pixels | 0/20 | 20/20 | 10/10 | 10/10 |
| Three-frame occlusion | 0/20 | 0/20 | 0/10 | 0/10 |
| Gaussian blur, 1.2 pixels | 20/20 | 20/20 | 0/10 | 10/10 |

The first version used fixed BGR thresholds and a 30-pixel association radius. Switching to hue and saturation with a brightness floor and increasing the radius to 42 pixels for a single candidate recovered the dark and shifted examples. The updated tracker detected 80 of 100 events. It produced zero false alerts across 100 negative clips and no duplicates. Precision was 80/80 and recall was 80/100. No wrong nonempty plate was returned. Blur suppressed every readable identifier. Complete occlusion interrupted the required continuous dwell time, so those misses do not count as correctly unresolved plates. These results cannot estimate performance on street footage.

## Reproduce

From the repository root with the Python environment activated, run the following. The last command fetches public evaluation data and model weights to the specified cache. Keep that cache outside the repository.

```sh
python -m pulse.train
python -m pulse.study
python -m pulse.vision
python -m pulse.camera_study
python -m pulse.bmd ../bmd-cache
```
