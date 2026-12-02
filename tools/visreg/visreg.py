#!/usr/bin/env python3
"""Visual regression harness for LightGUI (Python/XFrame).

Re-renders all 547 widget examples the same way the pythondoc sweep did
(see /opt/lightgui-docs/pythondoc/drive.py -- same Xvfb setup, same 2.5 s
settle, same `import -window root` screenshot, same crop to the example
window size), diffs each new screenshot against its golden with
ImageMagick `compare -metric RMSE`, and writes a per-widget PASS/FAIL
report.

Usage (from the repo root):
    tools/visreg/run.sh                  # full run: render + diff + report
    tools/visreg/run.sh --diff-only      # re-diff existing shots (no re-render)
    tools/visreg/run.sh --threshold 1.0  # FAIL above 1.0% normalized RMSE
    tools/visreg/run.sh --workers 4      # fewer parallel Xvfb workers
    tools/visreg/run.sh --update-goldens # bless current shots as new goldens

Goldens live in tools/visreg/goldens/ (vendored copy of the pythondoc
sweep shots, /opt/lightgui-docs/pythondoc/work/shots/, 547 PNGs).
Override with --golden-dir or VISREG_GOLDEN_DIR.

Threshold: normalized RMSE is reported as a percentage. Screenshots of
identical code can differ by a few pixels from font rendering /
anti-aliasing, so a small threshold is required. The default 0.5% was
calibrated so a clean tree passes with margin (see README.md); a real
drawing change moves far more pixels than that.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)  # workers import lightgui.palette before main() runs
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_GOLDEN_DIR = os.path.join(HERE, "goldens")
EXAMPLES = os.path.join(REPO, "examples")
DEFAULT_OUT = os.path.join(HERE, "out")
DEFAULT_THRESHOLD_PCT = 0.5  # normalized RMSE percent; see README.md

RMSE_RE = re.compile(r"\(([\d.eE+-]+)\)")


def slug(name):
    return name.lower()


def win_size(entry):
    return max(entry.default_w + 32, 220), max(entry.default_h + 32, 120)


def wait_for_x(display, timeout=15):
    sock = "/tmp/.X11-unix/X%d" % display
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.exists(sock):
            return True
        time.sleep(0.2)
    return False


def shot_is_blank(path):
    try:
        from PIL import Image, ImageStat
        im = Image.open(path).convert("L")
        return ImageStat.Stat(im).stddev[0] < 2.0
    except Exception:
        return None


def crop_to_window(path, entry):
    from PIL import Image
    w, h = win_size(entry)
    im = Image.open(path)
    im.crop((0, 0, min(w, im.width), min(h, im.height))).save(path)


def render_one(name, display, out_dir, logs_dir):
    """Run one example under Xvfb on *display*, screenshot it.

    Mirrors drive.py run_one() in /opt/lightgui-docs/pythondoc/drive.py.
    Returns dict with ok / reason / blank / shot.
    """
    from lightgui.xframe.palette import PALETTE
    by_name = {e.name: e for e in PALETTE}
    e = by_name[name]
    s = slug(name)
    ex = os.path.join(EXAMPLES, s + ".py")
    png = os.path.join(out_dir, s + ".png")
    logp = os.path.join(logs_dir, s + ".log")
    env = dict(os.environ)
    env["DISPLAY"] = ":%d" % display
    env["PYTHONPATH"] = REPO + os.pathsep + env.get("PYTHONPATH", "")
    result = {"name": name, "slug": s, "ok": False, "reason": "",
              "blank": None, "shot": png}
    if not os.path.exists(ex):
        result["reason"] = "example missing: %s" % ex
        return result
    chk = subprocess.run([sys.executable, "-m", "py_compile", ex],
                         capture_output=True, text=True, timeout=60)
    if chk.returncode != 0:
        result["reason"] = "py_compile failed: " + chk.stderr.strip()[:300]
        return result
    with open(logp, "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(
            [sys.executable, ex], env=env,
            stdout=logf, stderr=subprocess.STDOUT,
            start_new_session=True)
        try:
            time.sleep(2.5)
            if proc.poll() is not None:
                result["reason"] = "exited early rc=%s; log: %s" % (
                    proc.returncode,
                    open(logp, encoding="utf-8", errors="replace").read()[-400:])
                return result
            shot = subprocess.run(
                ["import", "-window", "root", png], env=env,
                capture_output=True, text=True, timeout=30)
            if shot.returncode != 0 or not os.path.exists(png):
                result["reason"] = "screenshot failed: " + shot.stderr[:300]
                return result
            crop_to_window(png, e)
        finally:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait(timeout=5)
    logtxt = open(logp, encoding="utf-8", errors="replace").read()
    if "Traceback" in logtxt:
        result["reason"] = "traceback during run: " + \
            logtxt.split("Traceback", 1)[1][:300].replace("\n", " | ")
        return result
    result["blank"] = shot_is_blank(png)
    result["ok"] = True
    return result


def diff_one(golden, new, diff_png):
    """Compare two PNGs with ImageMagick RMSE.

    Returns (diff_pct or None, reason). diff_pct is the normalized RMSE
    as a percentage (0.0 = identical). `compare` exits 1 on any
    difference, so the return code is ignored; the metric on stderr
    is what matters.
    """
    if not os.path.exists(golden):
        return None, "no golden"
    if not os.path.exists(new):
        return None, "no new screenshot"
    try:
        from PIL import Image
        gw, gh = Image.open(golden).size
        nw, nh = Image.open(new).size
    except Exception as exc:
        return None, "unreadable png: %r" % exc
    if (gw, gh) != (nw, nh):
        return None, "size mismatch golden %dx%d vs new %dx%d" % (gw, gh, nw, nh)
    cmd = ["compare", "-metric", "RMSE", golden, new, diff_png]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    out = (proc.stderr or "") + (proc.stdout or "")
    m = RMSE_RE.search(out)
    if not m:
        return None, "compare produced no metric: %s" % out.strip()[:200]
    return float(m.group(1)) * 100.0, ""


def do_worker(display, namesfile, out_dir, logs_dir, results_path):
    names = [ln.strip() for ln in open(namesfile) if ln.strip()]
    xvfb = subprocess.Popen(["Xvfb", ":%d" % display, "-screen", "0",
                             "1280x900x24", "-nolisten", "tcp"])
    try:
        if not wait_for_x(display):
            raise RuntimeError("Xvfb :%d did not come up" % display)
        with open(results_path, "a", encoding="utf-8") as out:
            for n in names:
                try:
                    r = render_one(n, display, out_dir, logs_dir)
                except Exception as exc:  # noqa: BLE001
                    r = {"name": n, "slug": slug(n), "ok": False,
                         "reason": "worker exception: %r" % exc,
                         "blank": None,
                         "shot": os.path.join(out_dir, slug(n) + ".png")}
                out.write(json.dumps(r) + "\n")
                out.flush()
                print("[%d] %s: %s" % (display, n,
                      "OK" if r["ok"] else "FAIL " + r["reason"][:120]),
                      flush=True)
    finally:
        xvfb.terminate()
        try:
            xvfb.wait(timeout=5)
        except subprocess.TimeoutExpired:
            xvfb.kill()


def do_render(names, workers, out_dir, logs_dir):
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)
    results_path = os.path.join(out_dir, "render-results.jsonl")
    if os.path.exists(results_path):
        os.remove(results_path)
    chunks = [names[i::workers] for i in range(workers)]
    procs = []
    for i, chunk in enumerate(chunks):
        if not chunk:
            continue
        nf = os.path.join(out_dir, "worker-%d.txt" % i)
        with open(nf, "w", encoding="utf-8") as f:
            f.write("\n".join(chunk) + "\n")
        p = subprocess.Popen([sys.executable, __file__, "worker",
                              str(121 + i), nf, out_dir, logs_dir,
                              results_path])
        procs.append(p)
    for p in procs:
        p.wait()
    results = {}
    if os.path.exists(results_path):
        for ln in open(results_path):
            r = json.loads(ln)
            results[r["name"]] = r
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("names", nargs="*", help="widget names to check (default: all)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD_PCT,
                    help="FAIL above this normalized-RMSE percent (default %.2f)" % DEFAULT_THRESHOLD_PCT)
    ap.add_argument("--golden-dir", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--diff-only", action="store_true",
                    help="skip rendering; diff the shots already in --out-dir")
    ap.add_argument("--render-only", action="store_true",
                    help="render only; do not diff or write the report")
    ap.add_argument("--update-goldens", action="store_true",
                    help="copy current shots over the goldens (bless them)")
    args = ap.parse_args()

    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        # internal: visreg.py worker <display> <namesfile> <out> <logs> <results>
        do_worker(int(sys.argv[2]), sys.argv[3], sys.argv[4],
                  sys.argv[5], sys.argv[6])
        return 0

    sys.path.insert(0, REPO)
    from lightgui.xframe.palette import PALETTE
    all_names = [e.name for e in PALETTE]
    wanted = all_names if not args.names else args.names
    unknown = [n for n in wanted if n not in set(all_names)]
    if unknown:
        print("unknown widget(s): %s" % ", ".join(unknown), file=sys.stderr)
        return 2

    golden_dir = args.golden_dir or os.environ.get("VISREG_GOLDEN_DIR") or DEFAULT_GOLDEN_DIR
    out_dir = args.out_dir or os.environ.get("VISREG_OUT_DIR") or DEFAULT_OUT
    shots_dir = os.path.join(out_dir, "shots")
    logs_dir = os.path.join(out_dir, "logs")
    diffs_dir = os.path.join(out_dir, "diffs")

    render_results = {}
    if not args.diff_only:
        print("rendering %d widget(s) with %d workers ..." % (len(wanted), args.workers))
        render_results = do_render(wanted, args.workers, shots_dir, logs_dir)
        failed_render = [n for n in wanted
                         if not render_results.get(n, {}).get("ok")]
        print("render: ok=%d fail=%d" % (len(wanted) - len(failed_render), len(failed_render)))
        for n in failed_render:
            print("  RENDER FAIL %s: %s" % (n, render_results.get(n, {}).get("reason", "?")))
        if args.render_only:
            return 1 if failed_render else 0
    else:
        for n in wanted:
            p = os.path.join(shots_dir, slug(n) + ".png")
            render_results[n] = {"name": n, "slug": slug(n),
                                 "ok": os.path.exists(p),
                                 "reason": "" if os.path.exists(p) else "no shot in out dir",
                                 "blank": None, "shot": p}

    if args.update_goldens:
        os.makedirs(golden_dir, exist_ok=True)
        n = 0
        for name in wanted:
            src = os.path.join(shots_dir, slug(name) + ".png")
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(golden_dir, slug(name) + ".png"))
                n += 1
        print("blessed %d golden(s) into %s" % (n, golden_dir))
        return 0

    os.makedirs(diffs_dir, exist_ok=True)
    rows = []
    for name in wanted:
        r = render_results.get(name, {})
        row = {"name": name, "slug": slug(name),
               "render_ok": bool(r.get("ok")),
               "render_reason": r.get("reason", ""),
               "blank": r.get("blank"),
               "diff_pct": None, "diff_reason": "", "status": "FAIL"}
        if not r.get("ok"):
            row["diff_reason"] = "render failed: " + r.get("reason", "")
        else:
            golden = os.path.join(golden_dir, slug(name) + ".png")
            new = os.path.join(shots_dir, slug(name) + ".png")
            diff_png = os.path.join(diffs_dir, slug(name) + ".png")
            pct, reason = diff_one(golden, new, diff_png)
            row["diff_pct"] = pct
            row["diff_reason"] = reason
            if pct is None:
                row["status"] = "FAIL"
            elif pct <= args.threshold:
                row["status"] = "PASS"
                if os.path.exists(diff_png):
                    os.remove(diff_png)  # passing diffs are all-black; drop them
            else:
                row["status"] = "FAIL"
        rows.append(row)

    passes = [r for r in rows if r["status"] == "PASS"]
    fails = [r for r in rows if r["status"] == "FAIL"]
    report = {"threshold_pct": args.threshold,
              "golden_dir": golden_dir,
              "total": len(rows), "passed": len(passes), "failed": len(fails),
              "results": rows}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("# Visual regression report\n\n")
        f.write("Threshold: normalized RMSE <= %.3f%% passes. "
                "Goldens: `%s`.\n\n" % (args.threshold, golden_dir))
        f.write("**Total: %d, PASS: %d, FAIL: %d**\n\n" % (len(rows), len(passes), len(fails)))
        f.write("## Failures\n\n")
        if fails:
            f.write("| Widget | Diff % | Reason |\n|---|---|---|\n")
            for r in fails:
                pct = "%.4f" % r["diff_pct"] if r["diff_pct"] is not None else "-"
                f.write("| %s | %s | %s |\n" % (r["name"], pct, r["diff_reason"]))
        else:
            f.write("None.\n")
        f.write("\n## All results\n\n")
        f.write("| Widget | Status | Diff % |\n|---|---|---|\n")
        for r in rows:
            pct = "%.4f" % r["diff_pct"] if r["diff_pct"] is not None else "-"
            f.write("| %s | %s | %s |\n" % (r["name"], r["status"], pct))

    print("visreg: total=%d PASS=%d FAIL=%d (threshold %.3f%%)"
          % (len(rows), len(passes), len(fails), args.threshold))
    for r in fails:
        pct = "%.4f%%" % r["diff_pct"] if r["diff_pct"] is not None else "-"
        print("  FAIL %-28s diff=%s %s" % (r["name"], pct, r["diff_reason"]))
    print("report: %s" % os.path.join(out_dir, "report.md"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
