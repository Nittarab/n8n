#!/usr/bin/env python3
"""Assemble benchmark results.json from the files written by the workflow steps.

Usage: collect-results.py <result_dir> <src_dir>
"""
import hashlib
import json
import os
import sys
import xml.etree.ElementTree as ET


def kv(path):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.rstrip("\n")
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def find_junit(src_dir):
    candidates = [os.path.join(src_dir, "packages", "cli", "junit.xml")]
    for c in candidates:
        if os.path.exists(c):
            return c
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", ".turbo")]
        if "junit.xml" in files:
            return os.path.join(root, "junit.xml")
    return None


def find_lcov(src_dir):
    candidates = [os.path.join(src_dir, "packages", "cli", "coverage", "lcov.info")]
    for c in candidates:
        if os.path.exists(c):
            return c
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", ".turbo")]
        if "lcov.info" in files:
            return os.path.join(root, "lcov.info")
    return None


def lcov_totals(path):
    lines_found = lines_hit = 0
    functions_found = functions_hit = 0
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if line.startswith("LF:"):
            lines_found += int(line[3:] or 0)
        elif line.startswith("LH:"):
            lines_hit += int(line[3:] or 0)
        elif line.startswith("FNF:"):
            functions_found += int(line[4:] or 0)
        elif line.startswith("FNH:"):
            functions_hit += int(line[4:] or 0)
    return lines_found, lines_hit, functions_found, functions_hit


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    result_dir = sys.argv[1]
    src_dir = sys.argv[2]
    res = {}
    res.update(kv(os.path.join(result_dir, "runner-info.txt")))
    res.update(kv(os.path.join(result_dir, "timing.txt")))

    junit = find_junit(src_dir)
    if junit:
        root = ET.parse(junit).getroot()
        suites = list(root.iter("testsuite"))
        res["junit_path"] = junit
        res["junit_testsuites"] = len(suites)
        res["junit_tests"] = sum(int(s.get("tests", 0)) for s in suites)
        res["junit_failures"] = sum(int(s.get("failures", 0)) for s in suites)
        res["junit_errors"] = sum(int(s.get("errors", 0)) for s in suites)
        res["junit_skipped"] = sum(int(s.get("skipped", 0)) for s in suites)
        names = sorted({s.get("name", "") for s in suites})
        with open(os.path.join(result_dir, "junit-suites.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(names) + "\n")
        res["junit_suite_names_sha256"] = hashlib.sha256("\n".join(names).encode()).hexdigest()
    else:
        res["junit_path"] = "NOT_FOUND"

    lcov = find_lcov(src_dir)
    if lcov:
        lf, lh, fnf, fnh = lcov_totals(lcov)
        res["lcov_path"] = lcov
        res["lcov_lines_found"] = lf
        res["lcov_lines_hit"] = lh
        res["lcov_functions_found"] = fnf
        res["lcov_functions_hit"] = fnh
        res["lcov_sha256"] = sha256(lcov)
    else:
        res["lcov_path"] = "NOT_FOUND"

    summary = os.path.join(result_dir, "vitest-summary.txt")
    res["vitest_summary"] = open(summary, encoding="utf-8").read() if os.path.exists(summary) else ""

    server = os.environ.get("GITHUB_SERVER_URL", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    res["run_url"] = f"{server}/{repo}/actions/runs/{run_id}" if run_id else ""
    res["run_id"] = run_id
    res["run_attempt"] = os.environ.get("GITHUB_RUN_ATTEMPT", "")
    res["job_name"] = os.environ.get("GITHUB_JOB", "")

    out_path = os.path.join(result_dir, "results.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, sort_keys=True)
    print(json.dumps(res, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
