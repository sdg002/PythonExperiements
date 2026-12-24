# LOESS Demo

## Table of Contents

- [Overview](#overview)
- [Requirements](#requirements)
- [Run the Demo](#run-the-demo)
- [Compare Linear and Quadratic LOESS](#compare-linear-and-quadratic-loess)
- [How the Algorithm Works](#how-the-algorithm-works)
- [Output](#output)

## Overview

This demo uses LOESS (Locally Weighted Scatterplot Smoothing) to fit a smooth
curve to noisy sample data. It creates reproducible data, applies the smoother,
and plots the observations alongside the fitted curve.

## Requirements

The demo uses:

- `statsmodels` for the LOESS implementation
- `scikit-misc` for configurable polynomial degree
- `numpy` to generate sample data
- `matplotlib` to create the plot

Install these packages in the Python environment used to run the demo:

```bash
python -m pip install statsmodels scikit-misc numpy matplotlib
```

## Run the Demo

From this directory, run:

```bash
python demo001.py
```

### Compare Linear and Quadratic LOESS

Run the comparison demo:

```bash
python demo00-quadratic.py
```

It uses the same seeded sample data as `demo001.py`. The comparison fits both
curves with `scikit-misc`, using the same `span=0.2`; only the polynomial degree
differs (`degree=1` for linear and `degree=2` for quadratic). This keeps the
comparison focused on the local polynomial degree rather than differences
between packages. The plot also shows each fit's RMSE against the known
noise-free signal used to generate the sample data; lower RMSE means a closer
fit to that signal.

## How the Algorithm Works

The script generates 200 evenly spaced `x` values and calculates `y` from a
smooth sine-and-cosine curve with random noise. The random-number generator is
seeded with `42`, so each run uses the same sample data.

The call `lowess(y, x, frac=0.2, return_sorted=True)` smooths these observations:

1. For each `x` value, LOESS selects the nearest 20% of the observations by
   their `x` values. This local neighborhood determines which data points
   influence the estimate.
2. It gives nearby observations more influence using distance-based tricube
   weights, then fits a weighted local linear regression to estimate `y` at
   that `x`.
3. By default, `statsmodels` performs three residual-based reweighting
   iterations, reducing the influence of points with large residuals.
4. The estimates are returned sorted by `x` and drawn as the red LOESS curve.

The `frac` parameter controls the neighborhood size: a smaller value follows
local changes more closely, while a larger value produces a smoother curve.

In `demo00-quadratic.py`, `scikit-misc` uses `span` for the neighborhood size
and `degree` for the local polynomial. Degree 1 fits a local line; degree 2
fits a local quadratic. Both are fitted to the same observations with the same
span so their curves can be compared directly.

## Output

The chart is saved as `out/loess_demo.png` next to `demo001.py`. The script
creates the `out` directory if it does not already exist.

The comparison chart is saved as `out/loess_degree_comparison.png` next to
`demo00-quadratic.py`.
