"""Run: python pipeline.py   (Extract -> Validate/Transform -> Load -> Analyze)"""
import sys, logging
sys.path.insert(0, "src")
import extract, transform, load
from analysis import run_analysis

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("pipeline")

if __name__ == "__main__":
    log.info("Extracting quakes"); q_raw = extract.extract_quakes()
    log.info("Extracting sensors"); s_raw = extract.extract_sensors()
    q = transform.clean_quakes(q_raw)
    s = transform.build_features(transform.clean_sensors(s_raw))
    for rep in (transform.quality_report(q, "quakes"), transform.quality_report(s, "sensors")):
        log.info("DQ %s", rep)
    con = load.load(q, s)
    log.info("Loaded. Running analysis")
    run_analysis(con)
