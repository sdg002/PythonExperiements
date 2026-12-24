"""Demonstrate LOESS smoothing on noisy sample data."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from statsmodels.nonparametric.smoothers_lowess import lowess


def main() -> None:
    """Generate noisy data, smooth it with LOESS, and plot the result."""
    rng = np.random.default_rng(42)
    x = np.linspace(0, 10, 200)
    y = np.sin(x) + 0.3 * np.cos(2 * x) + rng.normal(0, 0.25, x.size)

    smoothed = lowess(y, x, frac=0.2, return_sorted=True)

    plt.scatter(x, y, s=18, alpha=0.5, label="Noisy observations")
    plt.plot(smoothed[:, 0], smoothed[:, 1], color="crimson", linewidth=2,
             label="LOESS fit")
    plt.title("LOESS smoothing")
    plt.xlabel("x")
    plt.ylabel("y")
    plt.legend()
    plt.tight_layout()
    output_dir = Path(__file__).parent / "out"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / "loess_demo.png"
    plt.savefig(output_path, dpi=150)
    print(f"Saved plot to {output_path}")


if __name__ == "__main__":
    main()
