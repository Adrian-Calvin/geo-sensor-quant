"""Quant analysis: test whether sensor anomaly days relate to nearby seismic activity."""
import numpy as np
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import ROOT


def run_analysis(con):
    df = con.execute("SELECT * FROM mart_signal WHERE z_mean IS NOT NULL").df()
    df["anom_day"] = df["anomaly_hours"] >= 3
    df["quake_day"] = df["quakes_500km"] > 0
    ct = np.array([[((df.anom_day) & (df.quake_day)).sum(), ((df.anom_day) & (~df.quake_day)).sum()],
                   [((~df.anom_day) & (df.quake_day)).sum(), ((~df.anom_day) & (~df.quake_day)).sum()]])
    out = ["Contingency [anom x quake]:", str(ct)]
    if ct.min() >= 0 and ct.sum(axis=0).all() and ct.sum(axis=1).all():
        odds, p = stats.fisher_exact(ct)
        out.append(f"Fisher exact: odds={odds:.2f}, p={p:.4f}")
    # permutation test on mean z-score, quake days vs not
    a, b = df.loc[df.quake_day, "z_mean"].values, df.loc[~df.quake_day, "z_mean"].values
    if len(a) > 5:
        obs = a.mean() - b.mean()
        pool, rng, cnt = np.concatenate([a, b]), np.random.default_rng(0), 0
        for _ in range(5000):
            rng.shuffle(pool)
            cnt += abs(pool[:len(a)].mean() - pool[len(a):].mean()) >= abs(obs)
        out.append(f"Permutation test mean-z diff={obs:.3f}, p={(cnt + 1) / 5001:.4f}")
    out.append("Interpretation: expect NO real link (null result). Reporting it honestly + multiple-testing caveats is the point.")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "findings.txt").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))

    ts = con.execute("SELECT station, day, pm25_mean FROM mart_station_daily").df()
    fig, ax = plt.subplots(figsize=(11, 5))
    for s, g in ts.groupby("station"):
        ax.plot(g["day"], g["pm25_mean"], label=s, lw=1)
    ax.set_title("Daily mean PM2.5 by station"); ax.legend(ncol=5, fontsize=7)
    fig.savefig(ROOT / "reports" / "pm25.png", dpi=120)
