"""Memory numbers on Linux and macOS. None means not read."""
import subprocess, sys
from pathlib import Path

def free_ram_mb():
    try:
        return next(int(l.split()[1]) // 1024 for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable"))
    except (OSError, StopIteration):
        return None

def rss_mb(pid):
    try:
        return next(int(l.split()[1]) // 1024 for l in Path(f"/proc/{pid}/status").read_text().splitlines() if l.startswith("VmRSS"))
    except (OSError, StopIteration):
        pass
    if sys.platform != "darwin": return None
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return int(out) // 1024 if out else None

def peak_rss_mb():
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // (1024 ** 2 if sys.platform == "darwin" else 1024)
