"""Public entry point: runs app.py in public mode (no broker login, no private storage, neutral wording).

Deploy on Streamlit Community Cloud with main file `public_app.py` and **no secrets**.
"""
import os
import runpy
from pathlib import Path

os.environ["TT_PUBLIC"] = "1"
runpy.run_path(str(Path(__file__).with_name("app.py")), run_name="__main__")
