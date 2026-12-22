"""Run the offline test suite and write the report to unit_out.txt.

Usage:  python run_tests.py
Exit code 0 = all tests passed.
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

if __name__ == "__main__":
    suite = unittest.TestLoader().discover(str(HERE / "tests"), top_level_dir=str(HERE))
    with open(HERE / "unit_out.txt", "w", encoding="utf-8") as report:
        result = unittest.TextTestRunner(stream=report, verbosity=2).run(suite)
    print(f"tests run: {result.testsRun}  failures: {len(result.failures)}  "
          f"errors: {len(result.errors)}  -> unit_out.txt")
    sys.exit(0 if result.wasSuccessful() else 1)
