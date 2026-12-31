import re, sys
from pathlib import Path
import numpy as np, pandas as pd, joblib

Y = ["TLC/SUM", "Starch/SUM"]

def snv(X):
    X = np.asarray(X, float)
    return (X - X.mean(1, keepdims=True)) / X.std(1, keepdims=True)

def load_scanner(path):
    """Index = (sample, repeat), columns = 257 sorted wavenumbers."""
    d = pd.read_csv(path)
    ids = d.iloc[:, 0]
    if ids.isna().any() or not (ids % 1 == 0).all():
        raise ValueError(f"{path}: first column must hold integer reading IDs")
    x = d.iloc[:, 1:]
    # a trailing comma in the CSV creates an empty, unnamed column: drop only those
    empty = [c for c in x.columns if (not str(c).strip() or str(c).startswith("Unnamed"))
             and x[c].astype(str).str.strip().isin(["", "nan"]).all()]
    x = x.drop(columns=empty)
    if x.shape[1] != 257:
        raise ValueError(f"{path}: expected 257 spectral channels, got {x.shape[1]}")
    x.columns = x.columns.astype(float)
    x = x[sorted(x.columns)].apply(pd.to_numeric, errors="coerce")
    if not np.isfinite(x.values).all():
        raise ValueError(f"{path}: missing or non-numeric spectral value")
    ids = ids.astype(int)
    if ids.duplicated().any():
        raise ValueError(f"{path}: duplicate reading IDs {ids[ids.duplicated()].tolist()}")
    x.index = pd.MultiIndex.from_arrays([ids // 10, ids % 10], names=["sample", "repeat"])
    return x.sort_index()

def resample_to_grid(scans, grid):
    """Linearly interpolate spectra onto an increasing target wavenumber grid."""
    source = np.asarray(scans.columns, dtype=float)
    target = np.asarray(grid, dtype=float)
    values = scans.to_numpy(dtype=float)
    if source.ndim != 1 or target.ndim != 1 or values.shape[1] != source.size:
        raise ValueError("Spectra and wavenumber grid have incompatible shapes")
    if not np.isfinite(source).all() or not np.isfinite(target).all() or not np.isfinite(values).all():
        raise ValueError("Spectra and wavenumber grids must contain only finite values")
    if np.any(np.diff(source) <= 0) or np.any(np.diff(target) <= 0):
        raise ValueError("Wavenumber grids must be strictly increasing")
    if target[0] < source[0] or target[-1] > source[-1]:
        raise ValueError("Target wavenumber grid extends beyond the input spectrum")
    if np.array_equal(source, target):
        return scans.copy()
    values = np.vstack([np.interp(target, source, row) for row in values])
    return pd.DataFrame(values, index=scans.index, columns=target)

def spread(scans):
    """How much the repeat scans disagree (after SNV)."""
    z = snv(scans)
    return float(np.sqrt(((z - z.mean(0)) ** 2).mean()))

def q_residual(spectrum, mean, P):
    """Part of a spectrum that the training spectra cannot explain."""
    r = spectrum - mean
    return float(np.sqrt(((r - r @ P.T @ P) ** 2).mean()))

def needs_review(scans, lim):
    return int(spread(scans) > lim["spread"] or q_residual(scans.mean(0), lim["mean"], lim["P"]) > lim["q"])

def predict_one(bundle, scanner, scans):
    """scans: DataFrame with the 3 scans of ONE sample on ONE scanner. Nothing is fitted here."""
    if scans.shape != (3, 257):
        raise ValueError(f"Need 3 scans x 257 channels, got {scans.shape}")
    scans = resample_to_grid(scans, bundle["grid"])
    v = scans.values.astype(float)
    out = {}
    for t in Y:
        m = bundle["models"][t]
        if scanner not in m["offsets"]:
            raise ValueError(f"No frozen transfer setting for scanner {scanner}")
        out[t] = float(np.ravel(m["model"].predict(v.mean(0)[None]))[0] - m["offsets"][scanner])
    out["review"] = int(needs_review(v, bundle["limits"]) or any(not 0 <= out[t] <= 100 for t in Y))
    return out

if __name__ == "__main__":   # python inference.py models/model.joblib data/raw/Scanner_41.csv 2
    bundle = joblib.load(sys.argv[1]); path = Path(sys.argv[2])
    scanner = int(re.search(r"(\d+)$", path.stem)[1])
    print(predict_one(bundle, scanner, load_scanner(path).loc[[int(sys.argv[3])]]))
