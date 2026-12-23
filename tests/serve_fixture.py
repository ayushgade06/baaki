"""TEST SERVER. Its readings are written from the hand labels, not by Patram. usage: serve_fixture.py PORT TMP_DIR"""
import os, pathlib, sys
HERE = pathlib.Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
os.environ["BAAKI_DB"] = str(pathlib.Path(sys.argv[2]) / "fixture.sqlite")
os.environ.setdefault("BAAKI_CHECKS_PER_HOUR", "10000")
import fixture_readings, uvicorn
from baaki import app, pipeline

setattr_ = type("M", (), {"setattr": staticmethod(setattr)})
fixture_readings.install(setattr_, {("central-2026-04", 11, "watch_unarmed", "any", "A"): (637, 371, 1003)})
pipeline.publish(app.DB)
pipeline.write_crops(app.DB)
print("TEST READINGS, NOT PATRAM OUTPUT", flush=True)
uvicorn.run(app.app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
