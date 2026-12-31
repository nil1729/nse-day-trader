#!/usr/bin/env python3
"""Adds one day packed by fetch.js to a run_day.py store.   python3 paper/ingest.py --store STORE --day 2027-01-01 FILE

FILE is any text that contains DAYBARS:...:END. A day already in the store is compared, never overwritten.
"""
import argparse
import base64
import gzip
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "nse-scanner"))
import nse  # noqa: E402


def unpack(text):
    m = re.search(r"DAYBARS:([A-Za-z0-9+/=]+):END", text)
    if not m:
        raise nse.ToolError("no packed day in that file")
    raw = gzip.decompress(base64.b64decode(m.group(1)))
    n = struct.unpack(">I", raw[:4])[0]
    head, nums, z, shift = json.loads(raw[4:4 + n].decode("utf-8")), [], 0, 0
    for b in bytearray(raw[4 + n:]):
        z |= (b & 127) << shift
        shift += 7
        if b < 128:
            nums.append(z // 2 if z % 2 == 0 else -(z + 1) // 2)
            z = shift = 0
    if len(nums) != 5 * sum(k for _, k in head["head"]):
        raise nse.ToolError("the packed day is damaged")
    it, out = iter(nums), {}
    for sym, count in head["head"]:
        slot, last, bars = -1, 0, []
        for _ in range(count):
            step, o, h, l, c = (next(it) for _ in range(5))
            slot, o = slot + step, o + last
            c += o
            bars.append([slot, o / 100.0, (h + max(o, c)) / 100.0, (min(o, c) - l) / 100.0, c / 100.0])
            last = c
        out[sym] = bars
    return head["day"], out


def add(store, day, got):
    path = lambda n: os.path.join(store, n)
    bars, nifty = nse.read_json(path("bars.json"), "bars"), nse.read_json(path("nifty.json"), "nifty")
    index = got.pop("NIFTY", None)
    if not index or len(got) < 100:
        raise nse.ToolError("only %d stocks%s for %s: not saved" % (len(got), "" if index else " and no Nifty", day))
    for sym, b in got.items():
        if any(not (0 < x[3] <= min(x[1], x[4]) + .011 and x[2] + .011 >= max(x[1], x[4])) for x in b):
            raise nse.ToolError("%s has an impossible bar: nothing saved" % sym)
    if day in nifty:
        both = [s for s in got if day in bars.get(s, {})]
        diff = [s for s in both if [list(x) for x in bars[s][day]] != got[s]]
        return "%s is already saved: %d stocks compared, %d differ, nothing changed" % (day, len(both), len(diff))
    for sym, b in got.items():
        bars.setdefault(sym, {})[day] = b
    nifty[day] = index
    nse.write_json(path("bars.json"), bars)
    nse.write_json(path("nifty.json"), nifty)
    full = sum(len(b) >= 72 for b in got.values())
    return "%s saved: %d stocks, %d with a full session, Nifty %d bars" % (day, len(got), full, len(index))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Add one packed day to the paper-trading store.")
    ap.add_argument("--store", required=True)
    ap.add_argument("--day", required=True)
    ap.add_argument("file")
    a = ap.parse_args(argv)
    day, got = unpack(nse.read_text(a.file))
    if day != a.day:
        raise nse.ToolError("the file holds %s, not %s" % (day, a.day))
    print(add(a.store, day, got))
    return 0


if __name__ == "__main__":
    nse.run(main)
