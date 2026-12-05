"""Latency data for every sample candidate in Docker mode: preparation time, time per suggestion, peak memory.

  python3 tools/latency.py [image]     (image default: submission; needs Docker and ./kit)
Writes doc/latency_raw.json and prints a table.
"""
import json, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.environ.get("KIT_DIR") or os.path.join(ROOT, "kit")
image = sys.argv[1] if len(sys.argv) > 1 else "submission"
rows = []
out = tempfile.mkdtemp()
for i in range(1, 7):
    for mode, script in (("copilot", os.path.join(ROOT, "tests/scripts/copilot_mixed.json")),
                         ("ai_only", os.path.join(KIT, "examples/scripts/demo_script.json"))):
        d = os.path.join(out, "c%d-%s" % (i, mode))
        r = subprocess.run([sys.executable, "-m", "harness", "run", "--docker-image", image, "--candidate",
                            "candidates/candidate_0%d" % i, "--script", script, "--mode", mode, "--out", d],
                           cwd=KIT, capture_output=True, text=True)
        lat = json.load(open(os.path.join(d, "latency.json")))
        err = open(os.path.join(d, "stderr.log")).read() if os.path.exists(os.path.join(d, "stderr.log")) else ""
        m = re.search(r"peak memory: (\d+) (\w+)", err)
        peak_mib = None
        if m:
            peak_mib = round(int(m.group(1)) / (1024.0 if m.group(2) == "kilobytes" else 1024.0 ** 2), 1)
        meth = lat["methods"]
        rows.append(dict(candidate="candidate_0%d" % i, mode=mode, exit=r.returncode, start_s=round(lat["start_seconds"], 3),
                         suggest_mean_s=round(meth.get("suggest", {}).get("mean_seconds", 0), 4),
                         suggest_max_s=round(meth.get("suggest", {}).get("max_seconds", 0), 4),
                         slowest_other_s=round(max(v["max_seconds"] for k, v in meth.items() if k != "start"), 4),
                         peak_rss_mib=peak_mib, vram_mib=0, violations=len(lat["violations"])))
json.dump(rows, open(os.path.join(ROOT, "doc/latency_raw.json"), "w"), indent=1)
print("%-12s %-8s %4s %8s %10s %10s %10s %8s %4s" % ("candidate", "mode", "exit", "start_s", "sugg_mean", "sugg_max", "slowest", "rss_MiB", "viol"))
for r in rows:
    print("%-12s %-8s %4d %8.2f %10.4f %10.4f %10.4f %8s %4d" % (r["candidate"], r["mode"], r["exit"], r["start_s"], r["suggest_mean_s"],
                                                           r["suggest_max_s"], r["slowest_other_s"], r["peak_rss_mib"], r["violations"]))
