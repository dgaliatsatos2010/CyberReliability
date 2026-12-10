"""Verify the code-only release archive; does NOT validate scientific claims."""
from pathlib import Path
import ast, csv, hashlib, io, sys, zipfile

def sha(b):
    return hashlib.sha256(b).hexdigest()

def verify(path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        assert len(names) == len(z.namelist()), "Duplicate ZIP names"
        assert z.testzip() is None, "ZIP CRC check failed"
        entries = [x.split("  ", 1) for x in z.read("RELEASE_SHA256SUMS.txt").decode().splitlines() if x.strip()]
        assert {n for _, n in entries} == names - {"RELEASE_SHA256SUMS.txt"}, "Manifest coverage mismatch"
        for h, n in entries:
            assert sha(z.read(n)) == h, f"Hash mismatch: {n}"
        provenance = list(csv.DictReader(io.StringIO(z.read("FILE_PROVENANCE.csv").decode())))
        for row in provenance:
            assert sha(z.read(row["path"])) == row["sha256"], f"Provenance mismatch: {row['path']}"
        py = sorted(n for n in names if n.endswith(".py"))
        for n in py:
            ast.parse(z.read(n), filename=n)
        excluded = (".log", ".pcap", ".pcapng", ".npz", ".npy", ".gz", ".zip", ".parquet", ".pkl", ".exe")
        assert not any(n.lower().endswith(excluded) for n in names), "Excluded file type found"
        print(f"PASS: {len(entries)} release digests, {len(provenance)} provenance digests, {len(py)} Python syntax checks.")
        print("Scope: package integrity and syntax only. No scientific or SciMLRigorBench certification.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python verify_release.py PATH_TO_RELEASE.zip")
    verify(Path(sys.argv[1]))
