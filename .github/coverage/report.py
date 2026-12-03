"""Report authored library source coverage, without a threshold."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

toolchain = sys.argv[1]
crate = (Path(__file__).resolve().parents[2] / "prime_factors").resolve()
source = crate / "src/lib.rs"


def stdout(*args, **kwargs):
    return subprocess.check_output(args, cwd=crate, text=True, **kwargs).strip()


with tempfile.TemporaryDirectory(prefix="prime-factors-coverage-") as tmp:
    work = Path(tmp)
    env = {
        **os.environ,
        "RUSTFLAGS": "-C instrument-coverage -Z coverage-options=branch",
        "CARGO_TARGET_DIR": str(work / "target"),
        "LLVM_PROFILE_FILE": str(work / "%p-%m.profraw"),
    }
    platform = stdout("rustc", "+" + toolchain, "-vV")
    host = next(line.split(": ", 1)[1] for line in platform.splitlines() if line.startswith("host: "))
    sysroot = Path(stdout("rustc", "+" + toolchain, "--print", "sysroot"))
    llvm = sysroot / "lib" / "rustlib" / host / "bin"
    cargo = stdout(
        "cargo", "+" + toolchain, "test", "--locked", "--test", "factorization",
        "--no-run", "--message-format=json", env=env,
    )
    rows = [json.loads(line) for line in cargo.splitlines()]
    binaries = [
        row["executable"] for row in rows
        if row.get("reason") == "compiler-artifact"
        and row.get("target", {}).get("kind") == ["test"]
        and row["target"]["name"] == "factorization" and row.get("executable")
    ]
    if len(binaries) != 1:
        raise RuntimeError("Expected exactly one instrumented integration test binary")
    subprocess.run(binaries, cwd=crate, env=env, check=True)
    raw = sorted(work.glob("*.profraw"))
    if not raw:
        raise RuntimeError("No raw coverage profile was produced")
    profile = work / "combined.profdata"
    stdout(llvm / "llvm-profdata", "merge", "-sparse", "-o", profile, *raw)
    coverage = json.loads(stdout(
        llvm / "llvm-cov", "export", "--summary-only",
        "-instr-profile", profile, binaries[0], source,
    ))
    entries = [
        entry for data in coverage["data"] for entry in data["files"]
        if Path(entry["filename"]).resolve() == source
    ]
    if len(entries) != 1:
        raise RuntimeError("Expected one report for the authored library")
    for kind in ("lines", "branches"):
        row = entries[0]["summary"][kind]
        if not row["count"]:
            raise RuntimeError(f"No measurable {kind}")
        print(f"AUTHORED {kind}: {row['covered']}/{row['count']} ({row['percent']:.2f}%)")
