# DAQ-M12 acceptance evidence

Status: software/simulator accepted; physical NI workflow unverified.

## Implemented workflow

Raw monitoring uses one configured acquisition stream for selected channels.
Recording is optional and creates separate, locally rebased raw sessions while
the stream continues. Qualification and processing remain optional. Sensorless
raw channels preserve unknown sensor metadata as null rather than inventing a
calibration or sensor identity. Existing session formats and qualification
reports remain supported.

## Software and simulator evidence

- Raw configuration and architecture tests: **47 passed**.
- Simulator CLI discovery and four-channel raw acquisition: **1,000 samples**
  acquired and task cleanup reported successful.
- `.venv-m00/Scripts/python -m pytest --no-cov tests/integration/test_simulated_daq.py tests/integration/test_open_acquisition_workflow.py tests/unit/application/test_m09_desktop_services.py tests/unit/application/test_open_acquisition_service.py -q`: **56 passed**. This covers monitoring without a session, repeated recordings, exact replay and boundaries, raw plot timing, selected ai1/ai3 signal mapping, and clipping events. Historical scientific scenarios retain strict channel matching.
- Simulator integration after the desktop real-time pacing correction: **7 passed**.
- Import-linter: **5 contracts passed**.
- `mypy src`: **passed**.
- Sensorless HDF5 round trip, full integrity inspection, exact replay, raw
  plotting and CSV sidecar, and TDMS export: **passed** in the focused
  `test_raw_session_without_sensor_metadata_round_trips_and_exports` test.
- Final static checks passed: `ruff check .`, `ruff format --check .` (248 files),
  `mypy src` (92 files), and `lint-imports` (5 contracts).
- `$env:QT_QPA_PLATFORM="offscreen"; python -m pytest -q -o addopts="" tests/gui`:
  **48 passed** after the GUI fix. Two additional missing-channel and repeated-
  recording GUI tests also passed.
- Full suite: `$env:QT_QPA_PLATFORM="offscreen"; .\.venv-m00\Scripts\python.exe -m pytest -q` produced **652 passed, 6 skipped** in 168.54 seconds, with **85.65%** coverage (85% required). A prior non-GUI run exposed a presenter compatibility failure; it was corrected before the passing full run.
- Experiment Setup hardware inventory follow-up on November 30, 2026:
  **158 focused tests passed** across desktop, NI adapter, fake-driver CLI,
  and architecture tests. The full offscreen suite ran with
  `python -m pytest -q` and reported **647 passed, 16 skipped** with **85.83%**
  coverage.
- Automatic input counts and disabled-row filtering follow-up: **199 focused
  tests passed**, and the final full offscreen run of `python -m pytest -q`
  reported **649 passed, 16 skipped** with **86.49%** coverage. Ruff, mypy, and
  all five import contracts passed.
- Custom USB-6451 rates follow-up: **184 focused tests passed**. The full
  offscreen `python -m pytest -q` run reported **650 passed, 16 skipped** with
  **85.95%** coverage. Ruff, mypy, the five import contracts, and the
  four-channel simulator CLI smoke test passed.
- Recording-folder recovery follow-up: **10 focused tests passed**. The final
  offscreen `python -m pytest -q` run had **650 passed, 16 skipped** and
  **86.51%** coverage. Ruff, mypy, and import contracts passed.

These are simulator/software results. They do not establish physical input
compatibility, wiring, sensor power, measured channel behavior, or NI task
release on the target chassis.

## Physical acceptance

The Experiment Setup hardware dropdown was verified in an offscreen NI-mode
GUI check on November 30, 2026. It listed a connected USB-6451 as
`USB-6451 [Dev1]` at startup. The active cDAQ-9171/NI-9239 profile reported a
configuration mismatch and kept Start monitoring disabled. This was a read-only
discovery check.

In the subsequent USB-6451 channel workflow check, the NI-mode desktop loaded
all eight differential input rows. Disabling six inputs and applying the row
filter left `Dev1/ai0` and `Dev1/ai7` visible. Monitoring acquired 10,000
samples per channel at a driver-reported 50,000 Hz and stopped in the completed
state. This physical check did not create a recording or verify the other
channels' measured signals.

An eight-channel USB-6451 follow-up verified acquisition and orderly stop at
both driver-reported limits, 0.023283064370807974 Hz and 1,000,000 Hz. At the
upper limit, monitoring acquired 300,000 samples per channel. A separate
record/replay check requested 123,456.7 Hz. DAQmx reported
123,456.79012345678 Hz, and the temporary recording reopened with both rates and
12,346 samples per channel. Replayed chunks used the actual rate.

An eight-channel USB-6451 recording check at 500,000 Hz exercised the folder
recovery path with all live traces hidden. Record rejected a missing parent,
prompted for an existing temporary folder, and continued monitoring. The
recording finalized and reopened with 350,000 samples per channel.

Manual verification on the NI cDAQ-9171 / NI-9239 remains **unverified**:
select physical channels, observe voltage, start and stop recording, reopen and
replay the recording, stop monitoring, and confirm task cleanup. No qualification
campaign, soak, or packaged release is claimed by this milestone.
