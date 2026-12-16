"""Exercise both D4 modes with the standard-library Gzip codec."""

import csv
import gzip
from pathlib import Path
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from compare_docker_text_compression import DOCKER_CODE, compare_measurements


class D4ModesTest(unittest.TestCase):
    def test_source_boundaries_and_summary(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            inputs = [b"a\n", b"b" * 130 + b"\n", b"c" * 5000]
            names = [f"{i}_ocean_current_log-info.log" for i in range(1, 4)]
            for name, data in reversed(list(zip(names, inputs))):
                (root / name).write_bytes(data)

            out = root / "output"
            path = out / "compression_measurements.csv"
            detail = out / "log_file_compression_measurements.csv"
            command = [
                sys.executable, str(DOCKER_CODE / "run_whole_file_compression_experiment.py"),
                "--input-dir", str(root), "--output-dir", str(out),
                "--algorithms", "gzip", "--repeats", "1",
            ]

            def run(*args):
                subprocess.run([*command, *args], check=True, stdout=subprocess.PIPE)
                with path.open(newline="") as f:
                    row, = csv.DictReader(f)
                self.assertEqual(row["source_files"].split(";"), names)
                self.assertEqual(row["integrity"], "pass")
                stats = next(r for r in compare_measurements(path, [2]) if r["algorithm"] == "gzip")
                self.assertEqual(stats["file_count"], 3)
                return row, stats

            row, stats = run("--d4-mode", "per-file")
            self.assertEqual(row["compression_unit_count"], "3")
            self.assertEqual(row["original_transfer_packet_count"], "4")
            self.assertEqual(stats["file_aggregation"], "equal_files")
            expected = mean(len(gzip.compress(data, 6, mtime=0)) / len(data) for data in inputs)
            self.assertAlmostEqual(stats["mean_compression_ratio"], expected)
            old_details = detail.read_bytes()

            # The Docker driver defaults to one aggregate. Reusing the output
            # directory must not carry over the previous per-file detail rows.
            row, stats = run()
            combined = b"".join(inputs)
            self.assertEqual(row["compression_unit_count"], "1")
            self.assertEqual(row["original_transfer_packet_count"], "2")
            self.assertEqual(stats["file_aggregation"], "aggregate")
            self.assertEqual(int(row["compressed_size_bytes"]), len(gzip.compress(combined, 6, mtime=0)))
            self.assertAlmostEqual(stats["mean_compression_ratio"], int(row["compressed_size_bytes"]) / len(combined))
            self.assertEqual(len(detail.read_text().splitlines()), 1)
            detail.write_bytes(old_details)
            with self.assertRaisesRegex(ValueError, "compression units"):
                list(compare_measurements(path, [2]))


if __name__ == "__main__":
    unittest.main()
