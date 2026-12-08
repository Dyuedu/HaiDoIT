"""Ephemeral official Spark image bootstrap for local/CI parity checks."""

import os
import subprocess
import sys
from pathlib import Path

subprocess.run(
    [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--quiet",
        "pytest==9.2.0",
        "pyarrow==25.0.1",
    ],
    check=True,
)
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"
os.environ["SPARK_HOME"] = "/opt/spark"
os.environ["PYTHONPATH"] = os.pathsep.join(
    ["/opt/spark/python", *map(str, Path("/opt/spark/python/lib").glob("*.zip"))]
)
raise SystemExit(
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-c",
            "tools/data_platform/pytest.ini",
            "tools/data_platform/tests/test_spark.py",
            "-q",
            "-p",
            "no:cacheprovider",
            "--basetemp=/tmp/haido-pytest",
        ],
        check=False,
    ).returncode
)
