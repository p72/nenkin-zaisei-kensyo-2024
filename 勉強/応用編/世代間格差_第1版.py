"""旧パスから第1版の図を再生成する。"""
from pathlib import Path
from runpy import run_path
if __name__ == "__main__":
    run_path(str(Path(__file__).resolve().parents[2] / "世代間格差/記事/第1版.py"), run_name="__main__")
