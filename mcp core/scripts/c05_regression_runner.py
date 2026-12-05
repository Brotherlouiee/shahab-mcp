"""Run the full Core unittest suite and report subtest totals for C05."""
from __future__ import annotations

import sys
import time
import unittest


class CountResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.subtests_run = 0
        self.subtest_failures = 0

    def addSubTest(self, test, subtest, err):
        self.subtests_run += 1
        if err:
            self.subtest_failures += 1
        super().addSubTest(test, subtest, err)


def main() -> int:
    started = time.monotonic()
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2, resultclass=CountResult).run(suite)
    elapsed = time.monotonic() - started
    print(
        f"WALL_SECONDS={elapsed:.3f} TESTS_RUN={result.testsRun} "
        f"FAILURES={len(result.failures)} ERRORS={len(result.errors)} "
        f"SKIPPED={len(result.skipped)} SUBTESTS={result.subtests_run} "
        f"SUBTEST_FAILURES={result.subtest_failures}"
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
