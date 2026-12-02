"""
run_all.py: runs the whole A3 pipeline in order. From the project root:

    pip install -r pipeline/requirements.txt
    python pipeline/run_all.py

Author: Luke Griscom (FA 550, A3). Code written with Claude (Opus 5.5); see amr_log.csv.
"""
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
for step in ["pipeline.py", "make_charts.py", "profile_data.py"]:
    print(f"\n=== {step} ===")
    runpy.run_path(str(HERE / step), run_name="__main__")
