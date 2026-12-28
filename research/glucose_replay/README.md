# TeleCare-AI longitudinal glucose research replay (2026-12-28)

Source: Michael Kahn, UCI Diabetes, [DOI 10.24432/C5T59G](https://doi.org/10.24432/C5T59G), CC BY 4.0. Historical patient logs from AIM 1994 with electronic and paper entries. Raw data is downloaded into the local research folder with SHA-256 validation; individual patient raw records are not redistributed. Requires Linux uncompress (gzip tools).

```bash
pip install -r research/glucose_replay/requirements.txt
python research/glucose_replay/run.py --data research/glucose_replay/data/raw/diabetes.zip --out research/glucose_replay/results
python -m unittest discover -s research/glucose_replay/tests -v
```

13,531 glucose code records / 70 distinct patient files; 14 invalid records excluded, one same timestamp collapsed. Patient-disjoint train/validation/test 42/14/14; 7,739/2,729/2,838 next-record lag windows. Validation selected histogram gradient boosting. Holdout MAE 57.56 mg/dL vs last-record baseline 69.82 and mean-of-three 60.02; RMSE 73.61 vs persistence 96.25. Approximately 17.57% relative MAE reduction from persistence only. Absolute errors large; **not suitable for clinical use**. The target is next recorded value, not a fixed-time or clinical deterioration prediction; timestamps may be fictitious scheduled paper times. No dosing recommendations, CGM claims or clinical benefit. Two protocol tests pass, two artifacts reload and produce finite outputs.

TRL4 ceiling; relevant chronic disease home monitoring environment, prospective independent validation with clinically adjudicated outcomes and safety evidence are required for TRL5.
