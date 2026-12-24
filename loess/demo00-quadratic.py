"""Compare degree-1 and degree-2 LOESS fits on the same sample data."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from skmisc.loess import loess


def main() -> None:
    """Fit and plot linear and quadratic LOESS curves."""
    rng = np.random.default_rng(42)
    x = np.linspace(0, 10, 200)
    true_y = np.sin(x) + 0.3 * np.cos(2 * x)
    y = true_y + rng.normal(0, 0.25, x.size)
    loess_x = x[:, np.newaxis]

    linear_model = loess(loess_x, y, span=0.2, degree=1)
    linear_model.fit()
    linear_fit = linear_model.predict(loess_x).values

    quadratic_model = loess(loess_x, y, span=0.2, degree=2)
    quadratic_model.fit()
    quadratic_fit = quadratic_model.predict(loess_x).values

    linear_rmse = np.sqrt(np.mean((linear_fit - true_y) ** 2))
    quadratic_rmse = np.sqrt(np.mean((quadratic_fit - true_y) ** 2))

    plt.scatter(x, y, s=18, alpha=0.45, label="Noisy observations")
    plt.plot(x, true_y, color="gray", linestyle="--", linewidth=1.5,
             label="True signal")
    plt.plot(x, linear_fit, color="royalblue", linewidth=2,
             label=f"LOESS degree 1 (linear), RMSE={linear_rmse:.3f}")
    plt.plot(x, quadratic_fit, color="darkorange", linewidth=2,
             label=f"LOESS degree 2 (quadratic), RMSE={quadratic_rmse:.3f}")
    plt.title("Like-for-like LOESS comparison (RMSE vs. true signal)")
    plt.xlabel("x")
    plt.ylabel("y")
    plt.legend()
    plt.tight_layout()

    output_dir = Path(__file__).parent / "out"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / "loess_degree_comparison.png"
    plt.savefig(output_path, dpi=150)
    print(f"Saved comparison to {output_path}")


if __name__ == "__main__":
    main()
