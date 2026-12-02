"""
FitVision AI - Entrypoint.

Run with:
    streamlit run run.py
"""
import runpy
import os

if __name__ == "__main__":
    main_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app", "ui", "main.py")
    runpy.run_path(main_path, run_name="__main__")
