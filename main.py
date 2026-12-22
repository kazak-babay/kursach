from gen_data import SIZES
from proba import run_benchmark


if __name__ == "__main__":
    run_benchmark(SIZES, 3, "full")
