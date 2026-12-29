#!/usr/bin/env python3
"""Kinect VMD Polish — clean up a MikuMikuDance motion (.vmd) file.

Built for Kinect motion capture, works on any .vmd: trim the frozen
start and the walk back to the PC, cut sections (undo/redo), lift the
feet, keep heels out of the floor, dynamic foot-lock using the
model's sole geometry and leg reach (with a Barefoot toggle that
recomputes the sole from the model's barefoot/shoes-off morph),
smooth jitter, repair spikes, thin
keyframes, mirror, change speed, stabilize the center, loop-fade,
presets, batch cleaning, and a command-line mode. Original files are
never overwritten unless you confirm it; saves are atomic and verified.

Run:  python fix-vmd-gui.py   (Python 3, no other dependencies)
"""
import datetime
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import threading
import webbrowser
import os
import struct
import tkinter as tk
import unicodedata
import urllib.request

VERSION = "1.71.1"
UPDATE_REPO = "Ryan10123/kinect-vmd-polish"
UPDATE_ASSET = "Kinect-VMD-Polish.exe"


def _version_tuple(text):
    parts = []
    for piece in str(text).lstrip("vV").split("."):
        digits = "".join(c for c in piece if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts) or (0,)


def fetch_latest_release(repo=UPDATE_REPO, timeout=15):
    """Latest GitHub release info for the in-app updater:
    {version, url, size, sha256, notes} or None when the
    release has no usable exe asset. Raises on network/HTTP
    errors so the caller can report them plainly."""
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/releases/latest",
        headers={"Accept": "application/vnd.github+json",
                 "User-Agent": f"Kinect-VMD-Polish/{VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    version = str(data.get("tag_name", "")).lstrip("vV")
    for asset in data.get("assets", []):
        if asset.get("name") != UPDATE_ASSET:
            continue
        url = asset.get("browser_download_url", "")
        if not url.startswith("https://github.com/"):
            return None
        digest = asset.get("digest") or ""
        return {"version": version, "url": url,
                "size": asset.get("size"),
                "sha256": digest.removeprefix("sha256:") or None,
                "notes": data.get("body") or ""}
    return None


def download_update(release, dest, progress=None, timeout=60):
    """Download the release exe to dest, verifying size and
    SHA-256 (GitHub's asset digest) before returning. A
    mismatch deletes the partial file and raises."""
    req = urllib.request.Request(
        release["url"],
        headers={"User-Agent": f"Kinect-VMD-Polish/{VERSION}"})
    hasher = hashlib.sha256()
    done = 0
    with urllib.request.urlopen(req, timeout=timeout) as resp, \
            open(dest, "wb") as fh:
        while True:
            chunk = resp.read(262144)
            if not chunk:
                break
            fh.write(chunk)
            hasher.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, release.get("size"))
    expected_size = release.get("size")
    if expected_size and done != expected_size:
        os.remove(dest)
        raise ValueError(
            f"download size {done} != release size {expected_size}")
    expected_hash = release.get("sha256")
    if expected_hash and hasher.hexdigest() != expected_hash:
        os.remove(dest)
        raise ValueError("download SHA-256 does not match the "
                         "GitHub release digest")
    return dest

# App icon: Lucide "footprints" (ISC License, lucide.dev),
# white on teal. License text ships in the installer kit
# (LICENSE-icon.txt) and credit is in Help > About.
ICON_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAPzUlEQVR42t2baZAd1XXH"
    "f/feXt4yO9oGhHYQiKUsjInEblHENpFtlkASL+WqOIntOJRTZWwcp2xZUcoLJafK8RaX"
    "qbic2CZIXnACNmaRoGSMDJYhgBAItKMZLSPN+rbuvvfkQ/d7Gs2MJGYkzES36n3pft19"
    "z/+e5X/OuVcx1lixQrNypQACqNa7Vy+zluXK2isENU9Z24FSisk0RESMOayQ7WLME8Zw"
    "f/9f3bGuLgMrVihWrnQjHxstxJpbDbettQDN3/3qB8TJx5VzS5TnI86CteCESTm0AmNQ"
    "2iBJjGi9UWn1zcG//uQPRso2NgBr1hhuu802f/2L5xLmvqV87zriBKnVAGy26mpM4CaJ"
    "HgCCiABGhSH4HhInj1Kr/u3g7Z/dWpdxNADZjZavf/l6wuBHGD1FShWLVgrQ/P8cDiei"
    "inmDdT3UovcN3P6Zh4eDkAJw662GtWtt8RtfuU773v2IyxHbBIXH6TCEBN94KF11cbK8"
    "9Hd3PlqXWWUOz7V85675IvppkHbixKKU4XQaIhbfM6B6lXJvG/jIp7exYoVOAQCapxfX"
    "qSC4Rspli9anl/ANg3BWFQpGoujxwf2lZQ0TaPn26r8gF/xIhsqnj9ofxxxUU8GjGr1v"
    "4GN33KNZv94Tl9whcSKoSevdT91QKIkTEZfcwfr1ni5u/f1VKL2YNNSZU/cdUJMTUUOt"
    "BkovLm79/VXaOHujCnwFuFPydqUxSuOA2FkSEbRSGD2pIqlTga+Mszd64rgcazlZaquV"
    "wonQV6sA0BKEtOULJM5ysFLGWkdLGIJSGU95M81AKbEWHJd7gsxT1nIyZMfTmsEoItCa"
    "P1t4ATctOI+Lp0xnWr5AzVm2HOrhnpdf4IdbnkcrhW8M7s0FQWMtAvM8JdLGSczF05re"
    "aoVLp5/Jv779nSztnDnqP2cWm7lu1lxuXnA+H3zwZ9SsxSjFmwqBExS06ZNZeaM1fdUq"
    "75g9n0du+QBLO2cSO0fsjso3SLJrN8xdwLev+xMqcTxZksmJeyajFKUo4pJpnfz43bfS"
    "GuaIncXXGl8bdvT38vCu7Wza342nNZ7WxM5x27mLeNfccxiMaphJAMKESY8Vwdeau/94"
    "OU1+kAlv2Ds0yCcff4hf7drGUByRWMeKpVfzhaXXAg4B/vLCt/DA9q1ZsHxzHaKesNOr"
    "VfnwhYt5y9QZRM7iKU13aZB3/vSH3LvlOawITX5IMQhYvWkj2/t78bVBAX804yymForE"
    "zo7JE7RSeFpjlGqEUE/rN8RsJgRA7BytuTy3L74MATQKpRQfX/dLXji4jylNzZmWOAJj"
    "KEURT3a9lvkeYUaxyKzmFmrWjhLKKE05iemtlOmPagxGEX2VCr2VMrUkwWh9SsmVN37b"
    "1/TXqty04DzOaetoqP5Du7Zz36sv014oUrN2BP927BkaaADgaU3RD0bxAa0UfbUKb5k2"
    "g1sWnM/iaTMIjcfeoUE27e/iwZ3beKW3h2IQ4ml9SkLpuAFQCsQ5rp89Ly2/ZHO4+4Vn"
    "EJFjWrQdMVkZQ+0HoxqfX3I1n73sSkJz9NQ+tOhi+mtVvrf5WVb9dgNDcUzB80a99w03"
    "Aesc+SBgaedMFBAYQ0+lzJPde8gHPs65MTODZj8YWcM8Kpz2Vyv8w2VXsnLptQTGI0qJ"
    "SuObNWtpDXP8/SVL+NXN76ezUKScJFnB6g8EgFKK2DmmFYrMamltXH/xcA/7SiUCbUat"
    "rIigjGZ+W3tD2GqScKhawWiNVopyFLF4+pl8Yck1WBGcCIEx1GzCoWoZozWhSd8dOcul"
    "08/kFze9j7YwJHbupFKu8QGQkZr2MEezHzRscHtfL4lNRjk0lTnMjjDPRWdMa1zbMzRA"
    "V2mQwKTJZ5QkfPTit+JpjXUOoxQ/eWULF3z/2yz+wXdZes+/841nn0ZECLQhcpZFZ0zl"
    "W8tuoBJHaPUHNAEnQtEPMMOc0OFqBWR0qVgpRTVJOK9jCmc3t5BIah7PHOimv1rFz8hR"
    "Sy7PtTNnA+AbTU+lzO3rH2RHfx+HqxU2Hejm9of/h/f/8mfEzmJU+twt55zPu+ctZKBW"
    "xSj9hwuDYznGY2WI1lreNWc+Sils1k/YsHcPSFp/iaxlVnMLs1vaUnNB8UTXHrpLg7Tn"
    "chilKPg+ZzS38F+bn+Xzv3ksY5Dpuz79tssx2iATJFTjBkArxWBcI7G24YCm5gugRnv2"
    "RFKHuXzeuenqak0liVm3ZweB7yMI1jk6cnlCYxoe/ZXew+CEemvKiRBbS0uhia898xTP"
    "9xzA14bEOS7vnMnlZ57NUBRNyCGOCwDJWODhapWBYR+c39ZB4PnIsI6RVopKHHPJtE4u"
    "nDIN6xxaKZ7e18XW3kPkPa9hQiOBq9lk1FUBjFZUoojvPLepQbSUUrxjznzssAV54wAQ"
    "wdeGA+USr/Qdalxf2H4G0wtFasOorVaKJLHctGAhRqmG/f/k1ZeO0p6xRuh5jNV8siKE"
    "gc8ju3dQimOCrHh99Vmz8IcB+oaagNGKKI7Z2L039eDW0pHLc9VZs4iSuBHaEudoy+d5"
    "7/yFAATGYzCK+MWOVwg9v+EPtFIMRDXiTEMAZjW3glaMlEdECI3HzoE+Xjrc04g6C9o6"
    "mFIoEFs77pA4bgBEQBvNQ7u2NTw9wDvmzMdZS+IciXMM1qpcNGUaC9o6SJxDAetf28n2"
    "vsPkPQ/JWniBMXSVBjlQLjUAuOiMqTQFIVbcmD6oliRszTRQRGgPc0zJ5UnEMV4rmEAY"
    "dOQ9n9/u62LP4AB+VlK48syzmdN+Bq1hjmmFIu1hjhvmnnMUDf7ljldxcgS0uk85VC7z"
    "fM/+Rphd0NbBvNY2qnY001PZKhwslxvvrucWbgJd63HnAgL4xnC4UubJ7tc4u3kRVhzz"
    "Wtt59oMfwbp0FUTSwqgAoTFUbcITXbsJRtiqVgrnLE927+WdcxYQO0doDMvOnsNzB/ah"
    "hxGu4bOIh1FurRT+GCz0DeMB9VWor1p9fq1BSEcuT3uYpyOXx9O6wfl39Pexc6CfcERB"
    "1IngeR6P7N6OFYeX0bp3z1uIGfb8SOLRFoZHnK1zDMW1NzgKKNX4SYbCgUr5uEQoXauM"
    "Lvf3MRRH6BFVOCdC3g945uA+XjzUg1Gp0Es6z2Jhx5RRCY8TwRjD3Na2I+E2iemv1VLA"
    "UIzHEXivi+I5hyQJJBbEIUpBuYxUa0c0QMFv9+5mb38fSmtagpBlcxfUN6hwcKAfGRxC"
    "rBuVMXpaUymX+e+XXuCiK5cRWUvB81k+cy537dxBvtiEc6mHj5yjzfdZ2NbReH5nXy/7"
    "eg7iaYNTMXgGZcyRkudxwqM+rvCJRSoV3FAJKVeQKELiDIgkgUyQukp/ccM6bvnh3dx8"
    "z/f42C9+ljq/DMShWg2SBJXY7PkjPxdbDIqfbnme2Dn8LEn604UXpAwxjsE6tHNUq1Xe"
    "Oq2Ts5pbG9Xn33XtoVwuY6xN51jO5lyppN84jkboY626VKu4chmJ4lEm0PiNGE1BgMkX"
    "yOfytIS5MUxBjfkeh5APAp7fv4+n9+5pdJkWd57F+VNnULM2rRFqDSLccO75Ry3suh3b"
    "AJVq5rC5SRSnMlSrx0xa9CjhncOVykgt4oQGPor7S1YVEtyIGH4iD22UIk5iHnhlS1Z3"
    "TIW+8uw5xOUS5Timr1pFtOLqWXOzzDGNRut3bScMgtHFmDoQtQhXKqcaO0Ie7yjXngk/"
    "1h/H5ATQSFjq/UAXRVQljc/1lRSlTtgDcCJo47Fu5zZcRrkF+OxVy7hx4SK8LHoExnDR"
    "tBnp/5Xiqa49dA300xyGxy6PKQXW4kpldLGQ7iaTkQCI4MqV1yW8E0Fpw/bew6hs9QA+"
    "eukSNr62m75KmU8tvaYRojyge2jwhHlG6Hm81HOQPQN9zG5tx4nQ2dRMZ1ZlHtlt0kqx"
    "qXsv4rLq8vFygbp2lyvoYr6Ra3j1m1KpknWJX1dSVAgCntq7m80H93PB1OkkzvHWzpn8"
    "/m8+Qc0mNAVhGrK0JrKW+17ejO/7x0xY6qywv1bh1cOHmN3antHlsRvX9Suv9feNr3Bh"
    "LVKtofJ5EEGn3j5Jnd3rtHfJanvlKOIf1z3YCGWRtRitaQpCoqw0bpTiS79ez+Z9XRSC"
    "4LgZm1IKsY7uwYHGh5RSdA8NsLu/l939vfSUS6OKtOOt3kgUp1FMZfuBXBSNvzXmHE25"
    "HD9/eTMf+vm9fPX65UwpFBv3A5MWLO564jFWbXiEpnye5ASTrWcIA1GtMdnEOW669/ts"
    "OXSQJEm4edHF/OeNf44VOantLC6K0J6Hh7UnjJXH8wXNYY7/ePZ3bNi1g/dffAmXds4k"
    "9AwvHNjH2hef46nXdtOUy73+FqAwCqhKklCOY5IkIUqSU1PDS9Jtv57EMQwjLBMBoSVf"
    "YO/QAP/82EMZ+1LgLNrzaMkXxq2maoxepNEadyr7gyJIHONh3YSFH24OgfHIF/xGd6ge"
    "Asdtoxzt9OqVZQScc3jDcgkZE67xOESHFudOEaBC4lyjsZE4N+HeXSmKECBx6U6S95y7"
    "iFqthm88bjrvwiPEFNhfHgKlJ5QKi3N4yOTZ+i4iaGN4aPtW7rzi2kat/0vXvYv3LlxE"
    "c5jjgqnTUweoNPuHhnhq725y/rFacic2g0m1d82KUAxD1u94lR+/+HwjtFoRlsyc3eAb"
    "krHA1RsfZ99AP6HnTXibhQZxkwkEESHn+3z0gZ/y2K5tBMYcRaPr223+bdNGvrbx1zTl"
    "CicMr8czAuNff+0nlFL5yQSC0ZpKknDv5v+la3CA1lyOnOfRW63wxJ5dfOrhB/iXjRvI"
    "+f7E26JKIUr1quKXP/c0xlxKEjtQk8YkVBZFytUqnucxtdiUbroslYCUfxxvP8KJVh7P"
    "11j7Oy1K/UYZA6JkspmCBloLBXK+z+FKmcEoojkMaQnzaZY54ZcrUcYgSv1GK8x9EscC"
    "MumOxUiW9dU7Ul6dW5y02xItcSwKc58uXeY24NwzKgwALJN0CHKqNtRZFQbg3DOly9wG"
    "zdtXJmi9Gs87QUJ9ugwRPE+h9WrevjJpHJkp5GWdDv1rpFy1aHWaHpkRqwo542rx4+WK"
    "WnakJrhypfO0/2FJkl58zyBiT8OFt/iekSTp9bT/4fop0qOPzX3lc9dhvPtxLodNElCn"
    "yfkhSTCeh9ZVbLK8dOeqxrG5VAPWrrWsWWNKd656lCR5jxjdo8Kcl2rC5GKK4473IlaF"
    "OU+M7iFJ3lO6c9WjrFljWLt2xCGJ225LQfjMqodNzV2ByKOqWDAqCDQiINTBmMyOUlKh"
    "sYiggkCrYsEg8qipuStKn1n18LGPztZHphoAxa/+0wcQ+TjWLlG+h1iXFk4na7BQ2eFp"
    "o9MOljEbUeqbpU9+/gcjZTs2ADDq+Hxx9cplgixX1l0hMMmPz7NdjH5Coe4v3bHihMfn"
    "/w+HiDzaDArwnwAAAABJRU5ErkJggg=="
)
from tkinter import filedialog, messagebox, simpledialog

# Verdict severity levels, measured as a PERCENT of the kept
# frames (Ryan's spec, 2026-12-27): 35 foot frames under the floor
# in a 548-frame motion is 6% - barely anything, not a red alarm -
# while the same 35 in a 60-frame clip is 58%. Bands:
#   <=10% trivial, <=25% minor, >25% serious. Levels:
#   0 none    - nothing to report (green)
#   1 trivial - a few frames (green note, "barely anything")
#   2 minor   - some frames (amber)
#   3 serious - many frames (red)
SEVERITY_COLORS = {0: "#7ee787", 1: "#7ee787",
                   2: "#ffb86b", 3: "#ff7b72"}


def pct_severity(pct):
    """Severity 0-3 for a percent of frames: <=10% trivial,
    <=25% minor, else serious. NaN is broken data, not a serious
    verdict by default (every NaN comparison is false, so it used
    to fall through to serious)."""
    if pct is None or (isinstance(pct, float) and math.isnan(pct)):
        return 0
    if pct <= 0:
        return 0
    if pct <= 10.0:
        return 1
    if pct <= 25.0:
        return 2
    return 3


def count_severity(count, total):
    """Severity 0-3 for `count` affected foot frames as a percent
    of `total` kept frames: <=10% trivial, <=25% minor, else
    serious. (Both feet can dip in one frame, so the percent can
    pass 100 on a motion that is under the floor throughout.)"""
    if count is None or total is None:
        return 0
    if (isinstance(count, float) and math.isnan(count)) or \
            (isinstance(total, float) and math.isnan(total)):
        return 0
    if count <= 0:
        return 0
    return pct_severity(100.0 * count / max(total, 1))


def hover_severity(drop):
    """Severity 0-3 for a leg-reach hover of `drop` units."""
    if drop is None or (isinstance(drop, float)
                        and math.isnan(drop)):
        return 0
    if drop <= 0.15:
        return 0
    if drop <= 0.35:
        return 1
    if drop <= 0.8:
        return 2
    return 3


def _clean_quat(q):
    """A usable unit quaternion: non-finite or (near-)zero input
    becomes identity, anything else is normalized. A NaN or
    non-unit IK quaternion used to poison foot-lock, reach, and
    Auto (the Auto dialog literally suggested "nan")."""
    # Fast path: struct-unpacked quaternions are already float
    # tuples, and this runs ~500k times on a long capture.
    if type(q) is tuple and len(q) == 4:
        x, y, z, w = q
        if type(x) is float and type(y) is float \
                and type(z) is float and type(w) is float:
            norm2 = x * x + y * y + z * z + w * w
            if math.isfinite(norm2) and norm2 >= 1e-24:
                if abs(norm2 - 1.0) < 1e-9:
                    return q
                norm = math.sqrt(norm2)
                return (x / norm, y / norm, z / norm, w / norm)
            return (0.0, 0.0, 0.0, 1.0)
    try:
        vals = tuple(float(v) for v in q)
    except (TypeError, ValueError):
        return (0.0, 0.0, 0.0, 1.0)
    if len(vals) != 4 or not all(math.isfinite(v) for v in vals):
        return (0.0, 0.0, 0.0, 1.0)
    norm = math.sqrt(sum(v * v for v in vals))
    if norm < 1e-12:
        return (0.0, 0.0, 0.0, 1.0)
    return tuple(v / norm for v in vals)


def _percentile(sorted_vals, q):
    """Proper interpolated percentile of a sorted list. Indexing
    int(n * 0.75) returned the maximum for n <= 4, so a handful
    of planted frames let the single worst stretch set the
    reach drop."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) \
        * (pos - lo)


def _foot_key(foot):
    """Cache identity for model geometry. id(foot) alone can be
    reused by a newly loaded model after the old dict is freed,
    which would serve the previous model's cached verdict."""
    if not foot:
        return None
    return (foot.get("ankle_y"), foot.get("sole_y"),
            foot.get("heel_dz"), foot.get("toe_dz"),
            foot.get("reach"), foot.get("barefoot_morph", ""))


def _dynamic_ik_floor(floor, foot):
    """IK height clamp with dynamic foot-lock on. A positive
    floor level must not hold a planted foot hovering, and the
    clamp must allow the negative offset a sole above the floor
    in rest pose needs (sole_y > 0: the planted offset is
    -sole_y, so clamping at 0 left the sole hovering sole_y)."""
    limit = 0.0
    if foot is not None:
        sole_y = foot.get("sole_y")
        if isinstance(sole_y, (int, float)) \
                and math.isfinite(sole_y):
            limit = min(limit, -sole_y)
    return min(floor, limit)


def read_vmd(path):
    d = open(path, "rb").read()
    if len(d) < 54 or not d.startswith(b"Vocaloid Motion Data 0002"):
        raise ValueError("not a VMD motion file (bad header)")
    n, = struct.unpack_from("<I", d, 50)
    if 54 + n * 111 > len(d):
        raise ValueError(
            f"truncated VMD file: header promises {n} bone frames "
            f"but the file ends early")
    off = 54
    series = {"センター": {}, "左足ＩＫ": {}, "右足ＩＫ": {}}
    tracked_quat = {}  # bone -> frame -> quat, for frozen checks
    center_pos = {}
    last = 0
    for _ in range(n):
        rec = d[off:off + 111]
        off += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        frame, = struct.unpack_from("<I", rec, 15)
        last = max(last, frame)
        if name in series:
            x, y, z = struct.unpack_from("<3f", rec, 19)
            series[name][frame] = y
            if name == "センター":
                center_pos[frame] = (x, y, z)
        if name in ("上半身", "下半身", "左腕", "右腕",
                    "左ひじ", "右ひじ", "左足", "右足"):
            tracked_quat.setdefault(name, {})[frame] = \
                struct.unpack_from("<4f", rec, 31)
    # Morph/camera/light/shadow/IK records carry frames too. A
    # morph-only or camera-only motion used to report last frame 0,
    # so trimming to "the end" silently dropped its whole tail.
    sections = split_tail(d[off:])
    if sections:
        for idx, recs in enumerate(sections):
            frame_at = 15 if idx == 0 else 0
            for rec in recs:
                frame, = struct.unpack_from("<I", rec, frame_at)
                last = max(last, frame)
    series["__tracked_quat__"] = tracked_quat
    return d, n, off, series, last, center_pos


def frozen_frames(series, start, end, min_len=15, center_pos=None):
    """Frames inside [start,end] where the body is genuinely still:
    body height barely changes AND the body does not travel. Checking
    only the per-frame height step flagged slow dancing as frozen
    (205 frames of gg.vmd), because small steps add up."""
    c = series.get("センター", {})
    frames = sorted(f for f in c if start <= f <= end)
    frozen = set()
    i = 0
    while i < len(frames):
        if not math.isfinite(c[frames[i]]):
            i += 1  # a NaN height is a glitch, not a freeze; it used
            continue  # to make every comparison false and freeze all
        lo = hi = c[frames[i]]
        x0 = z0 = None
        if center_pos and frames[i] in center_pos:
            x0, _, z0 = center_pos[frames[i]]
        j = i
        while j + 1 < len(frames):
            f = frames[j + 1]
            if not math.isfinite(c[f]):
                break
            if max(hi, c[f]) - min(lo, c[f]) > 0.05:
                break
            if x0 is not None and f in center_pos:
                x, _, z = center_pos[f]
                if ((x - x0) ** 2 + (z - z0) ** 2) ** 0.5 > 0.1:
                    break
            lo, hi = min(lo, c[f]), max(hi, c[f])
            j += 1
        if frames[j] - frames[i] >= min_len and j - i + 1 >= 3:
            # center still is not body still: an arm gesture over
            # a planted center (gg.vmd 355-378, elbow rotates 28
            # degrees) is dancing, not a freeze. Require tracked
            # bones to stay within ~3 degrees of their run-start
            # pose (quat dot > cos(1.5deg)) and IK heights flat.
            still = True
            for name in ("左足ＩＫ", "右足ＩＫ"):
                vals = [series[name][f] for f in frames[i:j + 1]
                        if f in series.get(name, {})
                        and math.isfinite(series[name][f])]
                if vals and max(vals) - min(vals) > 0.1:
                    still = False
            for bone, qframes in series.get(
                    "__tracked_quat__", {}).items():
                base = None
                for f in frames[i:j + 1]:
                    q = qframes.get(f)
                    if q is None or not all(
                            math.isfinite(v) for v in q):
                        continue
                    if base is None:
                        base = q
                    elif abs(sum(a * b for a, b in zip(q, base))) \
                            < 0.99966:
                        still = False
                        break
                if not still:
                    break
            if still:
                frozen.update(range(frames[i], frames[j] + 1))
                i = j + 1
                continue
        i += 1
    return frozen


def _quat_rotate(q, v):
    x, y, z, w = _clean_quat(q)
    vx, vy, vz = v
    cx, cy, cz = y * vz - z * vy, z * vx - x * vz, x * vy - y * vx
    return (vx + 2 * (y * cz - z * cy + w * cx),
            vy + 2 * (z * cx - x * cz + w * cy),
            vz + 2 * (x * cy - y * cx + w * cz))


def _quat_mul(a, b):
    ax, ay, az, aw = _clean_quat(a)
    bx, by, bz, bw = _clean_quat(b)
    return _clean_quat(
        (aw * bx + ax * bw + ay * bz - az * by,
         aw * by - ax * bz + ay * bw + az * bx,
         aw * bz + ax * by - ay * bx + az * bw,
         aw * bw - ax * bx - ay * by - az * bz))


def _quat_pow(q, t):
    """Fractional power of a quaternion (for PMX grant/append bones)."""
    x, y, z, w = _clean_quat(q)
    if w < 0:
        x, y, z, w = -x, -y, -z, -w
    s = math.sqrt(max(0.0, 1.0 - w * w))
    if s < 1e-8:
        return (0.0, 0.0, 0.0, 1.0)
    angle = math.acos(min(1.0, w)) * t
    k = math.sin(angle) / s
    return (x * k, y * k, z * k, math.cos(angle))


def _sole_contact_dy(quat, foot):
    """Lowest sole point below the ankle for this foot pitch, as a
    (negative) dy. The ankle/toe bones carry no keys in a Kinect
    capture, so foot pitch comes from the leg-IK bone rotation.
    Strong toe-down pitch is a toe-off: only the toe should touch,
    the heel staying up is natural and must not be flattened.
    Strong toe-up is a heel strike: only the heel touches."""
    if not all(math.isfinite(foot[k]) for k in
               ("ankle_y", "sole_y", "heel_dz", "toe_dz")):
        return 0.0
    sole_drop = foot["ankle_y"] - foot["sole_y"]
    heel = _quat_rotate(quat, (0.0, -sole_drop, foot["heel_dz"]))[1]
    toe = _quat_rotate(quat, (0.0, -sole_drop, foot["toe_dz"]))[1]
    if heel - toe > 0.45:  # toe well below heel: toe-off / tiptoe
        return toe
    if toe - heel > 0.45:  # heel strike
        return heel
    mid = _quat_rotate(
        quat, (0.0, -sole_drop, (foot["heel_dz"] + foot["toe_dz"]) / 2))[1]
    return min(heel, mid, toe)


def _planted_frames(frames, kept, raise_by, ankle_y):
    """Frames where a foot is low and barely moving horizontally:
    planted, as opposed to swinging through a step. Speed comes
    from the nearest previous kept key divided by the frame gap:
    with sparse IK keys f-1 is usually absent, so speed used to
    read 0 and a fast sparse foot was classified planted and
    XZ-locked to its run median. A cut/frozen gap starts a new
    segment, so no speed is measured across it."""
    seg = _segments(kept)
    planted = {}
    prev = None  # (frame, x, z) of the previous kept key
    for f in kept:
        if f not in frames:
            continue
        x, y, z = frames[f][:3]
        if not all(math.isfinite(v) for v in (x, y, z)):
            planted[f] = False
            prev = None
            continue
        speed = 0.0
        if prev is not None and seg.get(prev[0]) == seg.get(f) \
                and f > prev[0]:
            speed = ((x - prev[1]) ** 2
                     + (z - prev[2]) ** 2) ** 0.5 / (f - prev[0])
        planted[f] = y + raise_by < 0.7 and speed < 0.15
        prev = (f, x, z)
    return planted


def _ik_frames(d, n):
    """Leg-IK records by bone and frame: (x, y, z, quat)."""
    pos = {"左足ＩＫ": {}, "右足ＩＫ": {}}
    p = 54
    for _ in range(n):
        rec = d[p:p + 111]; p += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        if name in pos:
            frame, = struct.unpack_from("<I", rec, 15)
            pos[name][frame] = struct.unpack_from("<3f", rec, 19) + \
                (_clean_quat(struct.unpack_from("<4f", rec, 31)),)
    return pos


def hip_positions(d, n, foot, kept, processed=None):
    """World position of each hip (leg bone origin) per kept frame,
    by forward kinematics down the model's bone chain using the
    motion's center/waist/lower-body keys. The leg IK target hangs
    off the root, not the center, so if the captured body sits too
    high for the model's legs, no IK setting can plant the foot:
    the ankle stops a leg-length short of the target and hovers."""
    chains = foot.get("chains") or {}
    wanted = {name for chain in chains.values() for name, *_ in chain}
    wanted |= {g for chain in chains.values()
               for _, _, g, _, _ in chain if g}
    records = {}
    p = 54
    for _ in range(n):
        rec = d[p:p + 111]; p += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        if name in wanted:
            frame, = struct.unpack_from("<I", rec, 15)
            records.setdefault(name, {})[frame] = (
                struct.unpack_from("<3f", rec, 19),
                _clean_quat(struct.unpack_from("<4f", rec, 31)))
    if processed:
        # smoothing/despike/loop/stabilize output replaces the raw
        # record, so reach is measured on what fix() will emit
        for (name, frame), pose in processed.items():
            if name in wanted:
                records.setdefault(name, {})[frame] = pose
    hips = {}
    # Sorted key lists once per bone: re-sorting inside the
    # per-frame loop was 237k sorts on a 2552-frame capture.
    sorted_keys = {name: sorted(frames_map)
                   for name, frames_map in records.items()}
    for side, chain in chains.items():
        hips[side] = {}
        for f in kept:
            pos = (0.0, 0.0, 0.0)
            quat = (0.0, 0.0, 0.0, 1.0)
            prev_rest = (0.0, 0.0, 0.0)
            for name, rest, grant, ratio, grant_move in chain:
                # interpolate/hold sparse keys like the sole
                # simulation does: a groove bone keyed once at
                # frame 0 offsets the whole model, and exact-frame
                # lookup read it as identity everywhere else
                frames_map = records.get(name, {})
                off, q = _interp_pose(
                    sorted_keys.get(name, []), frames_map, f)
                if grant:
                    g_map = records.get(grant, {})
                    g_off, g_q = _interp_pose(
                        sorted_keys.get(grant, []), g_map, f)
                    if grant_move:
                        off = tuple(off[k] + g_off[k] * ratio
                                    for k in range(3))
                    else:
                        q = _quat_mul(q, _quat_pow(g_q, ratio))
                moved = tuple(rest[k] - prev_rest[k] + off[k]
                              for k in range(3))
                r = _quat_rotate(quat, moved)
                pos = tuple(pos[k] + r[k] for k in range(3))
                quat = _quat_mul(quat, q)
                prev_rest = rest
            hips[side][f] = pos
    return hips


def reach_center_drop(d, n, kept, raise_by, ankle_y, foot,
                      processed=None):
    """How far the whole body must drop for planted feet to reach
    the floor, or 0 if the legs already reach. Kinect retargeting
    onto a shorter model leaves the hip too high (gg.vmd: hip about
    11.0, leg reach 9.32, planted sole hovering 0.7-0.8 units);
    lowering the center is the only fix, the IK target cannot pull
    the ankle past a straight leg."""
    if not foot or not foot.get("chains") or not foot.get("reach"):
        return 0.0
    if not math.isfinite(foot["reach"]):
        return 0.0
    pos = _ik_frames(d, n)
    if processed:
        for (name, frame), (p, q) in processed.items():
            if name in pos and frame in pos[name]:
                pos[name][frame] = p + (_clean_quat(q),)
    hips = hip_positions(d, n, foot, kept, processed=processed)
    deficits = []
    for side, name in (("左", "左足ＩＫ"), ("右", "右足ＩＫ")):
        frames = pos[name]
        planted = _planted_frames(frames, kept, raise_by, ankle_y)
        rest = foot["ik_rest"][side]
        for f in kept:
            if not planted.get(f) or f not in hips.get(side, {}):
                continue
            x, y, z, quat = frames[f]
            if not all(math.isfinite(v) for v in (x, y, z)):
                continue  # broken frame: skip, never poison the drop
            desired = -_sole_contact_dy(quat, foot) - ankle_y
            target = (rest[0] + x, rest[1] + desired, rest[2] + z)
            hip = hips[side][f]
            if not all(math.isfinite(v) for v in hip + target):
                continue
            deficits.append(math.dist(hip, target) - foot["reach"])
    deficits = [v for v in deficits if math.isfinite(v)]
    if not deficits:
        return 0.0
    deficits.sort()
    # 75th percentile over all planted frames: drop only when most
    # planted frames cannot reach (gg.vmd), not when a minority of
    # frames stretch (the other capture: median deficit negative,
    # a percentile of only the positive tail over-lowered it)
    drop = _percentile(deficits, 0.75)
    if drop <= 0.1:
        return 0.0
    return round(min(drop + 0.03, 2.5), 3)

def foot_lock_adjustments(d, n, kept, raise_by, ankle_y, foot=None,
                          processed=None, ik_floor=None):
    """Per-frame IK height corrections: a planted foot eases so its
    sole sits on the floor. With model geometry (foot) that means
    accounting for foot pitch: a toe-down foot needs its ankle
    higher than rest height or the toe digs in, and the old
    ankle-offset-0 target ignored both pitch and sole thickness.
    `processed` carries the smoothing/despike/loop output pose per
    (bone, frame): the correction is computed against that signal,
    because fix() adds it to the processed height. Computing it
    from the original height double-corrected a repaired dip
    (despike raised the frame, then the full original correction
    landed on top and the sole hovered)."""
    pos = _ik_frames(d, n)
    if processed:
        for (name, frame), (p, q) in processed.items():
            if name in pos and frame in pos[name]:
                pos[name][frame] = p + (_clean_quat(q),)
    adj = {}
    seg = _segments(kept)
    cap_bound = 0
    cap_worst = 0.0
    planted_total = 0

    seg_list = [seg[f] for f in kept]

    def smooth_series(raw):
        # smooth over ~7 frames so contact eases in and out, without
        # blending across a cut (missing frames used to dilute the
        # average toward zero at every cut edge). Center-weighted:
        # a flat 7-frame average diluted the correction at contact
        # edges and left toe-down feet digging through the floor.
        # Triangular kernel [1,2,3,4,3,2,1] is a 4-wide box
        # convolved with itself, so two prefix-sum passes per
        # contiguous segment replace the 7-tap inner loop. This
        # runs up to 33x per foot in the convergence loop.
        # Missing/non-finite frames contribute 0 to both the
        # value and weight convolutions, exactly as skipping
        # them in the tap loop did.
        out = {}
        start_i = 0
        while start_i < len(kept):
            end_i = start_i + 1
            while end_i < len(kept) \
                    and seg_list[end_i] == seg_list[start_i] \
                    and kept[end_i] == kept[end_i - 1] + 1:
                end_i += 1
            seg_vals = []
            seg_ind = []
            for i in range(start_i, end_i):
                v = raw.get(kept[i])
                if v is None or not math.isfinite(v):
                    seg_vals.append(0.0)
                    seg_ind.append(0.0)
                else:
                    seg_vals.append(v)
                    seg_ind.append(1.0)
            for arr in (seg_vals, seg_ind):
                # box sums B[i] = sum arr[i-3..i], in place via
                # a padded prefix sum, then S[i] = sum B[i..i+3]
                prefix = [0.0]
                for v in arr:
                    prefix.append(prefix[-1] + v)
                box = [prefix[i + 1] - prefix[max(0, i - 3)]
                       for i in range(len(arr))]
                prefix = [0.0]
                for v in box:
                    prefix.append(prefix[-1] + v)
                arr[:] = [prefix[min(len(box), i + 4)]
                          - prefix[i]
                          for i in range(len(box))]
            for i in range(start_i, end_i):
                w = seg_ind[i - start_i]
                out[kept[i]] = seg_vals[i - start_i] / w \
                    if w else 0.0
            start_i = end_i
        return out

    for name, frames in pos.items():
        planted = _planted_frames(frames, kept, raise_by, ankle_y)
        raw = {}
        target = {}  # desired emitted IK offset (y + raise + adj)
        for f in kept:
            if f not in frames:
                continue
            x, y, z, quat = frames[f]
            if not planted.get(f) or not all(
                    math.isfinite(v) for v in (x, y, z)):
                raw[f] = 0.0
                continue
            planted_total += 1
            if foot:
                desired = -_sole_contact_dy(quat, foot) - ankle_y
            else:
                desired = 0.0
            if ik_floor is not None and math.isfinite(ik_floor):
                # the emitted offset is clamped at ik_floor, so a
                # target below it is unreachable by construction
                desired = max(desired, ik_floor)
            target[f] = desired
            raw[f] = max(min(desired - (y + raise_by), 1.5), -1.5)
            if not math.isfinite(raw[f]):
                raw[f] = 0.0
        adj_y = smooth_series(raw)

        def residual(f):
            y = frames[f][1]
            emitted = y + raise_by + adj_y.get(f, 0.0)
            if ik_floor is not None and math.isfinite(ik_floor):
                emitted = max(emitted, ik_floor)
            return target[f] - emitted

        # Iterate the correction to convergence on sustained
        # sections. The +-1.5 cap (plus the 0.0 dynamic clamp)
        # silently left a deep section under the floor in one
        # pass from a raw capture: Ryan's leg-lift capture,
        # frames ~198-607, IK pinned at y=0.0 after the capped
        # correction, soles ~0.45 under, 90% under in that
        # quarter; re-running foot-lock on the output fixed it
        # because the second pass started within the cap. A
        # sustained run of same-sign residual is a real deep
        # section, not a glitch, so keep applying capped,
        # smoothed residual passes until it converges. Isolated
        # frames keep the cap (a one-frame dip is despike's job,
        # and fully correcting it would spike the foot), and any
        # residual left over is reported via cap_bound so the
        # verdict can warn instead of staying silent.
        eligible = set()
        run = []
        for f in kept:
            if f in target and abs(residual(f)) > 0.02 and (
                    not run or (f - run[-1] <= 3
                                and seg.get(f) == seg.get(run[-1])
                                and (residual(f) > 0)
                                == (residual(run[-1]) > 0))):
                run.append(f)
            else:
                if len(run) >= 4:
                    eligible.update(run)
                run = [f] if f in target \
                    and abs(residual(f)) > 0.02 else []
        if len(run) >= 4:
            eligible.update(run)
        for _ in range(32):
            if not eligible:
                break
            worst = max(abs(residual(f)) for f in eligible)
            if worst < 0.005:
                break
            step = {f: (max(min(residual(f), 1.5), -1.5)
                        if f in eligible else 0.0)
                    for f in raw}
            for f, v in smooth_series(step).items():
                adj_y[f] = adj_y.get(f, 0.0) + 0.95 * v
        for f in target:
            r = residual(f)
            if abs(r) > 0.05:
                cap_bound += 1
                cap_worst = max(cap_worst, abs(r))
        for f in kept:
            adj[(name, f)] = adj_y.get(f, 0.0)
        # foot-slide lock: a planted foot should not skate sideways.
        # Lock x/z to the median of each planted run, eased at edges.
        # Runs never bridge a cut: a 1-2 frame cut used to join the
        # planted runs either side and teleport the pre-cut foot to
        # the post-cut median x/z.
        planted_frames = [f for f in kept
                          if planted.get(f) and f in frames
                          and all(math.isfinite(v)
                                  for v in frames[f][:3])]
        runs = []
        for f in planted_frames:
            if runs and f - runs[-1][-1] <= 3 \
                    and seg.get(f) == seg.get(runs[-1][-1]):
                runs[-1].append(f)
            else:
                runs.append([f])
        for run in runs:
            if len(run) < 5:
                continue
            xs = sorted(frames[f][0] for f in run)
            zs = sorted(frames[f][2] for f in run)
            mx, mz = xs[len(xs) // 2], zs[len(zs) // 2]
            for i, f in enumerate(run):
                edge = min(i, len(run) - 1 - i, 3) / 3.0
                x, y, z = frames[f][:3]
                adj[(name, f, "xz")] = ((mx - x) * edge, (mz - z) * edge)
    # Planted frames the correction still could not plant (cap
    # bound on an isolated glitch, or a section too deep for the
    # iteration budget): (count, planted_total, worst residual).
    # The verdict warns on this instead of staying silent.
    adj[("__cap_bound__",)] = (cap_bound, planted_total, cap_worst)
    return adj

def _bone_records(d, n, wanted):
    """Position/rotation records for the wanted bones, by frame."""
    records = {}
    p = 54
    for _ in range(n):
        rec = d[p:p + 111]; p += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        if name in wanted:
            frame, = struct.unpack_from("<I", rec, 15)
            records.setdefault(name, {})[frame] = (
                struct.unpack_from("<3f", rec, 19),
                _clean_quat(struct.unpack_from("<4f", rec, 31)))
    return records


def _interp_pose(keys, frames, f):
    """Linear pose interpolation between keyframes (MMD's bezier
    curves differ in detail; linear is close enough to measure
    sole height between thinned keys)."""
    if not keys:
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)
    hit = frames.get(f)
    if hit is not None:
        return hit[0], _clean_quat(hit[1])
    if f <= keys[0]:
        pos, quat = frames[keys[0]]
        return pos, _clean_quat(quat)
    if f >= keys[-1]:
        pos, quat = frames[keys[-1]]
        return pos, _clean_quat(quat)
    lo, hi = 0, len(keys) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if keys[mid] <= f:
            lo = mid
        else:
            hi = mid
    a, b = keys[lo], keys[hi]
    if a == f:
        pos, quat = frames[a]
        return pos, _clean_quat(quat)
    t = (f - a) / (b - a)
    pa, qa = frames[a]
    pb, qb = frames[b]
    qa, qb = _clean_quat(qa), _clean_quat(qb)
    if sum(x * y for x, y in zip(qa, qb)) < 0:
        qb = tuple(-v for v in qb)
    pos = tuple(pa[k] + (pb[k] - pa[k]) * t for k in range(3))
    q = [qa[k] + (qb[k] - qa[k]) * t for k in range(4)]
    return pos, _clean_quat(q)


def _processed_poses(smoothed, despiked, loop_blend=None):
    """{(bone, frame): (pos, quat)} after smoothing, despike, and
    loop fade, in the order fix() applies them. Foot-lock and the
    sole simulation measure against this signal so the correction
    is not applied twice."""
    out = {}
    for source in (despiked, smoothed, loop_blend or {}):
        for key, vals in source.items():
            out[key] = (tuple(vals[:3]), _clean_quat(vals[3:]))
    return out


def _loop_blend_values(d, n, kept, loop_fade, base=None):
    """Last-N-frames blend toward the first frame's pose, per bone,
    so the motion loops without a jump. {(bone, frame): 7-tuple}"""
    loop_blend = {}
    loop_fade = min(loop_fade, max(len(kept) - 1, 0))
    if not loop_fade:
        return loop_blend
    first, tail_frames = kept[0], kept[-loop_fade:]
    poses = {}
    p = 54
    for _ in range(n):
        rec = d[p:p + 111]; p += 111
        frame, = struct.unpack_from("<I", rec, 15)
        if frame == first or frame in tail_frames:
            name = rec[:15].split(b"\0")[0].decode(
                "shift_jis", "replace")
            if base and (name, frame) in base:
                vals = base[(name, frame)]
                poses.setdefault(name, {})[frame] = \
                    (tuple(vals[:3]), _clean_quat(vals[3:]))
            else:
                poses.setdefault(name, {})[frame] = (
                    struct.unpack_from("<3f", rec, 19),
                    _clean_quat(struct.unpack_from("<4f", rec, 31)))
    for name, frames in poses.items():
        if first not in frames:
            continue
        fp, fq = frames[first]
        if not all(math.isfinite(v) for v in fp):
            continue
        for i, f in enumerate(tail_frames):
            if f not in frames:
                continue
            t = (i + 1) / (loop_fade + 1)
            p0, q0 = frames[f]
            if not all(math.isfinite(v) for v in p0):
                continue
            fq2 = tuple(-v for v in fq) \
                if sum(a * b for a, b in zip(q0, fq)) < 0 else fq
            pos = tuple(p0[k] + (fp[k] - p0[k]) * t for k in range(3))
            q = [q0[k] + (fq2[k] - q0[k]) * t for k in range(4)]
            loop_blend[(name, f)] = pos + _clean_quat(q)
    return loop_blend


def _center_stabilize_adj(center_pos, kept, stabilize):
    """{frame: (dx, dz)} pulling slow sideways center drift toward
    a rolling median (Kinect skeleton wanders in place)."""
    center_adj = {}
    if not stabilize:
        return center_adj
    seg = _segments(kept)
    frames = [f for f in kept if f in center_pos
              and all(math.isfinite(v) for v in center_pos[f])]
    for i, f in enumerate(frames):
        window = [g for g in frames[max(0, i - 45):i + 46]
                  if seg[g] == seg[f] and abs(g - f) <= 45]
        xs = sorted(center_pos[g][0] for g in window)
        zs = sorted(center_pos[g][2] for g in window)
        mx, mz = xs[len(xs) // 2], zs[len(zs) // 2]
        x, y, z = center_pos[f]
        center_adj[f] = ((mx - x) * stabilize, (mz - z) * stabilize)
    return center_adj


def _sole_context(d, n, kept, raise_by, floor, smooth, thin,
                  despike, foot, ankle_y, dynamic,
                  loop_fade=0, stabilize=0.0, smart_thin=False,
                  center_pos=None):
    """Everything needed to simulate planted sole height for a
    candidate center lift, precomputed once: foot-lock
    adjustments, reach deficit, planted classification, the
    emitted (post-thinning) poses fix() would write, and one
    sample per planted frame (hip position as an affine function
    of the total center lift, IK target, sole contact drop) so
    scoring a center value is cheap. The simulation mirrors
    fix(): smoothing/despike/loop output is the base signal,
    foot-lock is computed against it, the dynamic floor clamp
    allows the negative planted offset, and center stabilize
    shifts the center x/z."""
    if not foot or not foot.get("chains") or not kept:
        return None
    if not math.isfinite(foot.get("reach") or float("nan")):
        return None
    # stages compose: despike first, smooth the repaired signal,
    # loop-blend the result. Each used to read the original, so
    # smoothing re-spread a repaired spike and loop fade threw
    # smoothing away in the seam.
    despiked = despiked_values(d, n, kept, despike) if despike else {}
    smoothed = smoothed_values(d, n, kept, smooth,
                               base=despiked) if smooth else {}
    loop_base = dict(despiked); loop_base.update(smoothed)
    loop_blend = _loop_blend_values(d, n, kept, loop_fade,
                                    base=loop_base) \
        if loop_fade else {}
    processed = _processed_poses(smoothed, despiked, loop_blend)
    if stabilize and center_pos:
        # stabilize shifts the emitted center x/z; fold it into the
        # processed center pose (base: processed or original record)
        center_adj = _center_stabilize_adj(center_pos, kept, stabilize)
        center_recs = _bone_records(d, n, {"センター"}).get(
            "センター", {})
        for f, (dx, dz) in center_adj.items():
            if ("センター", f) in processed:
                pos, quat = processed[("センター", f)]
            elif f in center_recs:
                pos, quat = center_recs[f]
            else:
                continue
            processed[("センター", f)] = (
                (pos[0] + dx, pos[1], pos[2] + dz), quat)
    ik_floor = _dynamic_ik_floor(floor, foot) if dynamic else floor
    adj = foot_lock_adjustments(d, n, kept, raise_by, ankle_y,
                                foot, processed=processed,
                                ik_floor=ik_floor) \
        if dynamic else {}
    needed = reach_center_drop(d, n, kept, raise_by, ankle_y, foot,
                               processed=processed)
    ik_pos = _ik_frames(d, n)
    for (name, frame), (pos, quat) in processed.items():
        if name in ik_pos and frame in ik_pos[name]:
            ik_pos[name][frame] = pos + (quat,)
    planted = {}
    for side, name in (("左", "左足ＩＫ"), ("右", "右足ＩＫ")):
        planted[side] = _planted_frames(ik_pos[name], kept,
                                        raise_by, ankle_y)
    if not any(any(p.values()) for p in planted.values()):
        return None
    wanted = {name for chain in foot["chains"].values()
              for name, *_ in chain}
    wanted |= {g for chain in foot["chains"].values()
               for _, _, g, _, _ in chain if g}
    wanted |= {"左足ＩＫ", "右足ＩＫ"}
    records = _bone_records(d, n, wanted)
    emitted = [f for i, f in enumerate(kept)
               if thin <= 1 or i % thin == 0 or i == len(kept) - 1]
    if thin > 1:
        seg = _segments(kept)
        emitted = sorted(set(emitted) | {
            f for i, f in enumerate(kept)
            if i == 0 or i == len(kept) - 1
            or seg[f] != seg[kept[i - 1]]
            or seg[f] != seg[kept[i + 1]]})
    if smart_thin and thin > 1:
        emitted_set = set(emitted)
        for name in ("センター", "左足ＩＫ", "右足ＩＫ"):
            frames = records.get(name, {})
            vals = [(f, frames[f][0][1]) for f in kept
                    if f in frames and math.isfinite(frames[f][0][1])]
            for i in range(1, len(vals) - 1):
                a, b, c = vals[i - 1][1], vals[i][1], vals[i + 1][1]
                if (b - a) * (c - b) < 0 and abs(b - a) > 0.05 \
                        and abs(c - b) > 0.05:
                    emitted_set.add(vals[i][0])
        emitted = sorted(emitted_set)
    poses = {}
    for name in wanted:
        frames = records.get(name, {})
        keys = sorted(frames)
        out = {}
        for f in emitted:
            pos, quat = _interp_pose(keys, frames, f)
            if (name, f) in processed:
                pos, quat = processed[(name, f)]
            if name in ("左足ＩＫ", "右足ＩＫ"):
                # fix() writes IK height from the processed record
                # plus lift/foot-lock, clamped; x/z come from the
                # processed record plus the foot-slide lock
                dx, dz = adj.get((name, f, "xz"), (0.0, 0.0))
                y = max(pos[1] + raise_by
                        + adj.get((name, f), 0.0), ik_floor) \
                    if math.isfinite(pos[1]) else pos[1]
                pos = (pos[0] + dx, y, pos[2] + dz)
            out[f] = (pos, quat)
        poses[name] = (sorted(out), out)
    # One sample per planted frame. Hip position is affine in the
    # total center lift (the lift shifts the center, and every
    # descendant bone with it), so evaluate the chain FK at lift
    # 0 and 1 and keep base + direction.
    samples = []
    for side, name in (("左", "左足ＩＫ"), ("右", "右足ＩＫ")):
        chain = foot["chains"][side]
        rest = foot["ik_rest"][side]
        for f in kept:
            if not planted[side].get(f):
                continue
            hips = []
            for total in (0.0, 1.0):
                pos = (0.0, 0.0, 0.0)
                quat = (0.0, 0.0, 0.0, 1.0)
                prev_rest = (0.0, 0.0, 0.0)
                for bname, brest, grant, ratio, grant_move in chain:
                    keys, frames = poses.get(bname, ([], {}))
                    off, q = _interp_pose(keys, frames, f)
                    if bname == "センター":
                        off = (off[0], off[1] + total, off[2])
                    if grant:
                        gkeys, gframes = poses.get(grant, ([], {}))
                        g_off, g_q = _interp_pose(gkeys, gframes, f)
                        if grant_move:
                            off = tuple(off[k] + g_off[k] * ratio
                                        for k in range(3))
                        else:
                            q = _quat_mul(q, _quat_pow(g_q, ratio))
                    moved = tuple(brest[k] - prev_rest[k] + off[k]
                                  for k in range(3))
                    r = _quat_rotate(quat, moved)
                    pos = tuple(pos[k] + r[k] for k in range(3))
                    quat = _quat_mul(quat, q)
                    prev_rest = brest
                hips.append(pos)
            keys, frames = poses[name]
            off, q = _interp_pose(keys, frames, f)
            target = tuple(rest[k] + off[k] for k in range(3))
            dy = _sole_contact_dy(q, foot)
            if not all(math.isfinite(v)
                       for v in hips[0] + hips[1] + target + (dy,)):
                continue  # broken frame: skip, never poison stats
            direction = tuple(hips[1][k] - hips[0][k]
                              for k in range(3))
            samples.append((hips[0], direction, target, dy))
    if not samples:
        return None
    return {"kept": kept, "needed": needed, "planted": planted,
            "poses": poses, "foot": foot, "dynamic": dynamic,
            "cap_bound": adj.get(("__cap_bound__",), (0, 0, 0.0)),
            "samples": samples}


def _sole_stats(ctx, center_lift):
    """Simulated planted sole heights for one center lift value:
    reach-limited ankle (the leg cannot stretch past straight),
    sole contact point rotated by foot pitch, thinning
    interpolation included. The accounting matches fix(): with
    foot-lock on, the internal reach drop always applies and
    the user's center lift adds on top of it (net body offset
    = center_lift - needed), so every slider move shifts the
    body. It used to cancel negative lift up to the deficit,
    leaving a dead zone where the slider changed nothing. Score balances sole error against crouch:
    dropping the body further than the reach deficit needs is
    penalized, so Auto does not squat the model just to chase
    the last hover frame. Planted leg extension (hip-to-target
    distance over leg reach) is penalized below 0.93, because a
    forced foot plant with bent knees reads as crouching and
    amplifies Kinect IK jitter into visible leg twitch; the
    model should stand up straighter to correct instead
    (Ryan, 2026-12-28). Near-full extension past 0.995 is
    penalized lightly so Auto does not trade the crouch for
    knee-lock popping."""
    foot = ctx["foot"]
    needed = ctx["needed"]
    if not math.isfinite(center_lift):
        return None
    internal = needed if ctx["dynamic"] else 0.0
    total_center = center_lift - internal
    vals = []
    bend = 0.0
    lock = 0.0
    for hip0, direction, target, dy in ctx["samples"]:
        hip = tuple(hip0[k] + direction[k] * total_center
                    for k in range(3))
        dist = math.dist(hip, target)
        if foot["reach"]:
            ratio = dist / foot["reach"]
            bend += max(0.0, 0.93 - ratio)
            lock += max(0.0, ratio - 0.995)
        if dist <= foot["reach"] or not dist:
            ankle = target
        else:
            ankle = tuple(hip[k] + (target[k] - hip[k]) / dist
                          * foot["reach"] for k in range(3))
        vals.append(ankle[1] + dy)
    vals = [v for v in vals if math.isfinite(v)]
    if not vals:
        return None
    vals.sort()
    count = len(vals)
    mae = sum(abs(v) for v in vals) / count
    rms = math.sqrt(sum(v * v for v in vals) / count)
    under = sum(v < -0.02 for v in vals) / count
    hover = sum(v > 0.1 for v in vals) / count
    extra_drop = max(0.0, -total_center - needed)
    bend /= count
    lock /= count
    score = (mae + 0.35 * rms + 0.8 * under + 0.35 * hover
             + 0.10 * extra_drop + 2.0 * bend + 0.5 * lock)
    if not math.isfinite(score):
        return None
    return {"count": count, "median": vals[count // 2],
            "p10": _percentile(vals, 0.1),
            "p90": _percentile(vals, 0.9),
            "mae": mae, "rms": rms, "under_pct": 100.0 * under,
            "hover_pct": 100.0 * hover, "score": score,
            "bend": bend, "lock": lock,
            "cap_bound": ctx.get("cap_bound", (0, 0, 0.0)),
            "total_center": total_center, "needed": needed}


def planted_sole_stats(d, n, kept, raise_by, floor, center_lift,
                       smooth=0, thin=1, despike=0.0, foot=None,
                       ankle_y=1.0, dynamic=True, loop_fade=0,
                       stabilize=0.0, smart_thin=False,
                       center_pos=None):
    """Public wrapper: simulated planted sole stats for settings."""
    ctx = _sole_context(d, n, kept, raise_by, floor, smooth, thin,
                        despike, foot, ankle_y, dynamic,
                        loop_fade=loop_fade, stabilize=stabilize,
                        smart_thin=smart_thin, center_pos=center_pos)
    return _sole_stats(ctx, center_lift) if ctx else None


def optimize_center_lift(d, n, kept, raise_by, floor, smooth=0,
                         thin=1, despike=0.0, foot=None,
                         ankle_y=1.0, dynamic=True, loop_fade=0,
                         stabilize=0.0, smart_thin=False,
                         center_pos=None):
    """Choose the center lift that measurably plants the soles
    best (see _sole_stats score), instead of the reach-deficit
    heuristic alone: the 75th-percentile deficit left about 10%
    of planted frames hovering on gg.vmd. Candidates cover the
    whole Center lift slider range down to -5: the search used
    to stop at -(needed cap 2.5 + 0.6) = -3.1, so a body
    captured 5 units too high could never be suggested its -5.
    The crouch penalty in the score stops the drop where sole
    gains flatten. Returns (center_lift, stats) or None without
    model geometry."""
    ctx = _sole_context(d, n, kept, raise_by, floor, smooth, thin,
                        despike, foot, ankle_y, dynamic,
                        loop_fade=loop_fade, stabilize=stabilize,
                        smart_thin=smart_thin, center_pos=center_pos)
    if ctx is None:
        return None
    best = None
    # Center lift adds on top of foot-lock's internal drop, so
    # search the slider range directly: negative values drop
    # further than the deficit, positive values raise the body
    # back toward (or past) its captured height.
    centers = {0.0, -5.0}
    c = -5.0
    while c <= 2.0:
        centers.add(round(c, 2))
        c += 0.05
    for center in sorted(centers):
        if center == 0:
            center = 0.0  # never suggest "-0.0"
        stats = _sole_stats(ctx, center)
        if stats is None or not math.isfinite(stats["score"]):
            continue
        if best is None or stats["score"] < best[1]["score"] - 1e-9:
            best = (center, stats)
    return best

def _remap_tail(tail, start, end, frozen, remap, emitted=None, mirror=False):
    """Shift the frame numbers after the bone records (morphs, camera,
    lights, self-shadow, IK on/off) to match the trimmed timeline.
    Records before Start move to frame 0, records in cut sections or
    past End are dropped. Returns None if the tail does not parse
    cleanly, so the caller can decide instead of silently writing
    frame numbers that no longer match the timeline."""
    emitted_sorted = sorted(emitted) if emitted is not None else None
    kept_sorted = sorted(remap)
    def mapped(f):
        if f < start:
            return 0
        if f > end:
            return None
        if f in frozen:
            # state set inside a cut (morph turned on, IK toggled)
            # persists after the splice in MMD; carry it to the
            # first kept frame after the cut, like bone carry,
            # instead of dropping it for the rest of the motion
            import bisect
            i = bisect.bisect_right(kept_sorted, f)
            if i >= len(kept_sorted):
                return None
            return remap[kept_sorted[i]]
        if emitted is not None and f not in emitted:
            # thinning dropped this frame's keyframes; keep the record
            # on the nearest kept frame at or before it instead of
            # deleting morph/camera/light changes outright
            import bisect
            i = bisect.bisect_left(emitted_sorted, f)
            if i == 0:
                return 0
            f = emitted_sorted[i - 1]
        return remap.get(f)
    out = bytearray()
    pos = 0
    try:
        # fixed-size sections: morph 23, camera 61, light 28, shadow 9
        for rec_len in (23, 61, 28, 9):
            if pos == len(tail):
                return bytes(out)
            count, = struct.unpack_from("<I", tail, pos); pos += 4
            kept = {}
            for _ in range(count):
                rec = bytearray(tail[pos:pos + rec_len])
                if len(rec) < rec_len:
                    return None
                pos += rec_len
                frame_at = 15 if rec_len == 23 else 0
                frame, = struct.unpack_from("<I", rec, frame_at)
                new = mapped(frame)
                if new is not None:
                    struct.pack_into("<I", rec, frame_at, new)
                    if mirror and rec_len == 28:
                        v, = struct.unpack_from("<f", rec, 16)
                        if math.isfinite(v):
                            struct.pack_into("<f", rec, 16, -v)
                    if mirror and rec_len == 61:
                        # camera: negate x position and y/z rotation
                        for at in (8, 24, 28):
                            v, = struct.unpack_from("<f", rec, at)
                            if math.isfinite(v):
                                struct.pack_into("<f", rec, at, -v)
                    if mirror and rec_len == 23:
                        # left wink must become right wink when mirrored
                        mname = rec[:15].split(b"\0")[0].decode(
                            "shift_jis", "replace")
                        rec[:15] = _encode_name(_swap_lr(mname), 15)
                    # records moved to frame 0 can collide (two morph
                    # keys before Start); keep the last one per name
                    key = (bytes(rec[:15]) if rec_len == 23 else b"", new)
                    kept.pop(key, None)
                    kept[key] = bytes(rec)
            out += struct.pack("<I", len(kept)) + b"".join(kept.values())
        if pos == len(tail):
            return bytes(out)
        # IK display section: frame, show flag, then name+enabled pairs
        count, = struct.unpack_from("<I", tail, pos); pos += 4
        kept = {}
        for _ in range(count):
            frame, = struct.unpack_from("<I", tail, pos)
            ik_count, = struct.unpack_from("<I", tail, pos + 5)
            rec_len = 9 + 21 * ik_count  # 20-byte name + enable flag
            rec = bytearray(tail[pos:pos + rec_len])
            if len(rec) < rec_len:
                return None
            pos += rec_len
            new = mapped(frame)
            if new is not None:
                struct.pack_into("<I", rec, 0, new)
                if mirror:
                    for k in range(ik_count):
                        at = 9 + 21 * k
                        iname = rec[at:at + 20].split(b"\0")[0].decode(
                            "shift_jis", "replace")
                        rec[at:at + 20] = _encode_name(_swap_lr(iname), 20)
                kept.pop(new, None)
                kept[new] = bytes(rec)
        out += struct.pack("<I", len(kept)) + b"".join(kept.values())
        if pos != len(tail):
            return None
        return bytes(out)
    except (struct.error, IndexError):
        return None


def remap_tail(tail, start, end, frozen, remap, emitted=None, mirror=False):
    """remap_tail, falling back to the untouched tail if it does not
    parse. fix() uses _remap_tail directly so it can refuse instead
    of writing mismatched frame numbers."""
    result = _remap_tail(tail, start, end, frozen, remap, emitted, mirror)
    return tail if result is None else result


def _segments(kept):
    """Map each kept frame to a segment id; a gap (cut/frozen
    section) starts a new segment. Smoothing windows must not blend
    across a cut: the frames either side can be seconds apart."""
    seg, current, prev = {}, 0, None
    for f in kept:
        if prev is not None and f != prev + 1:
            current += 1
        seg[f] = current
        prev = f
    return seg


def smoothed_values(d, n, kept, radius, base=None):
    """Moving-average positions and rotations over +/- radius frames,
    per bone, to take the Kinect jitter out. Returns {(bone, frame):
    (x, y, z, qx, qy, qz, qw)}. Window follows the kept-frame order,
    so it never blends across a cut."""
    by_bone = {}
    pos = 54
    kept_set = set(kept)
    for _ in range(n):
        rec = d[pos:pos + 111]; pos += 111
        frame, = struct.unpack_from("<I", rec, 15)
        if frame not in kept_set:
            continue
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        if base and (name, frame) in base:
            vals = base[(name, frame)]
            by_bone.setdefault(name, {})[frame] = \
                (tuple(vals[:3]), tuple(vals[3:]))
        else:
            by_bone.setdefault(name, {})[frame] = (
                struct.unpack_from("<3f", rec, 19),
                struct.unpack_from("<4f", rec, 31))
    seg = _segments(kept)
    out = {}
    for name, frames in by_bone.items():
        order = [f for f in kept if f in frames]
        for i, f in enumerate(order):
            lo, hi = max(0, i - radius), min(len(order), i + radius + 1)
            wsum = 0.0
            acc = [0.0] * 7
            ref = frames[f][1]
            for j in range(lo, hi):
                if seg[order[j]] != seg[f] or abs(order[j] - f) > radius:
                    continue
                w = radius + 1 - abs(order[j] - f)
                p, q = frames[order[j]]
                if not (math.isfinite(p[0]) and math.isfinite(p[1])
                        and math.isfinite(p[2])
                        and math.isfinite(q[0])
                        and math.isfinite(q[1])
                        and math.isfinite(q[2])
                        and math.isfinite(q[3])):
                    continue  # one NaN used to poison the whole window
                if q[0] * ref[0] + q[1] * ref[1] \
                        + q[2] * ref[2] + q[3] * ref[3] < 0:
                    q = tuple(-v for v in q)
                for k in range(3):
                    acc[k] += w * p[k]
                for k in range(4):
                    acc[3 + k] += w * q[k]
                wsum += w
            if not wsum:
                continue
            vals = [v / wsum for v in acc]
            qlen = sum(v * v for v in vals[3:]) ** 0.5
            quat = [v / qlen for v in vals[3:]] if qlen else [0, 0, 0, 1]
            out[(name, f)] = tuple(vals[:3] + quat)
    return out


def despiked_values(d, n, kept, threshold, base=None):
    """Median-filter outlier repair: a frame whose position or rotation
    jumps far from the 5-frame median (a one-frame Kinect glitch) is
    replaced by that median. Normal motion is untouched."""
    by_bone = {}
    pos = 54
    kept_set = set(kept)
    for _ in range(n):
        rec = d[pos:pos + 111]; pos += 111
        frame, = struct.unpack_from("<I", rec, 15)
        if frame not in kept_set:
            continue
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        if base and (name, frame) in base:
            vals = base[(name, frame)]
            by_bone.setdefault(name, {})[frame] = \
                (tuple(vals[:3]), tuple(vals[3:]))
        else:
            by_bone.setdefault(name, {})[frame] = (
                struct.unpack_from("<3f", rec, 19),
                struct.unpack_from("<4f", rec, 31))
    seg = _segments(kept)
    out = {}
    for name, frames in by_bone.items():
        order = [f for f in kept if f in frames]
        for i, f in enumerate(order):
            window = [frames[g] for g in order[max(0, i - 2):i + 3]
                      if seg[g] == seg[f] and abs(g - f) <= 2]
            if len(window) < 3:
                continue
            med = []
            for k in range(3):
                vals = sorted(w[0][k] for w in window
                              if math.isfinite(w[0][k]))
                if not vals:
                    med = None
                    break
                med.append(vals[len(vals) // 2])
            if med is None:
                continue
            ref = frames[f][1]
            # Sign-align window quats once, not once per component
            # (the old version recomputed the dot product 4x).
            aligned = []
            for w in window:
                q = w[1]
                if not all(math.isfinite(v) for v in q):
                    continue
                if q[0] * ref[0] + q[1] * ref[1] \
                        + q[2] * ref[2] + q[3] * ref[3] < 0:
                    q = (-q[0], -q[1], -q[2], -q[3])
                aligned.append(q)
            qmed = []
            for k in range(4):
                vals = sorted(q[k] for q in aligned)
                if not vals:
                    qmed = [0, 0, 0, 1]
                    break
                qmed.append(vals[len(vals) // 2])
            qlen = sum(v * v for v in qmed) ** 0.5
            qmed = [v / qlen for v in qmed] if qlen else [0, 0, 0, 1]
            p0, q0 = frames[f]
            finite = all(math.isfinite(v) for v in p0 + q0)
            pos_dev = max(abs(p0[k] - med[k]) for k in range(3)) if finite else 0
            quat_dev = max(abs(q0[k] - qmed[k]) for k in range(4)) if finite else 0
            if not finite or pos_dev > threshold or quat_dev > threshold / 2:
                out[(name, f)] = tuple(med + qmed)
    return out


def fix(src, dst, start, end, raise_by, floor, remove_frozen=False, cuts=(),
        dynamic=False, ankle_y=1.0, smooth=0, thin=1, center_lift=0.0, mirror=False, speed=1.0, stabilize=0.0, loop_fade=0, linear_interp=False, strip_single=False, model_name=None, despike=0.0, smart_thin=False, foot=None):
    # Validate every numeric setting up front. Bad values used to
    # crash (smooth=-1 divided by zero), hang (end=10**7 built a
    # ten-million-frame list), or silently write NaN/inf into the
    # motion (foot lift NaN, speed inf collapsing to one frame).
    for label, value in (("start frame", start), ("end frame", end),
                         ("smoothing", smooth), ("thinning", thin),
                         ("loop fade", loop_fade)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{label} must be a whole number, got {value!r}")
    for label, value in (("foot lift", raise_by), ("floor level", floor),
                         ("center lift", center_lift), ("speed", speed),
                         ("center stabilize", stabilize),
                         ("spike repair", despike), ("ankle height", ankle_y)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not math.isfinite(value):
            raise ValueError(f"{label} must be a finite number, got {value!r}")
    if start < 0 or end < start:
        raise ValueError(f"invalid frame range: {start} to {end}")
    if end - start > 2_000_000:
        raise ValueError(
            f"frame range {start} to {end} is too large "
            "(over 2,000,000 frames); trim it first")
    if smooth < 0 or smooth > 30:
        raise ValueError(f"smoothing must be between 0 and 30, got {smooth}")
    if thin < 1 or thin > 1000:
        raise ValueError(f"thinning must be between 1 and 1000, got {thin}")
    if loop_fade < 0 or loop_fade > 100000:
        raise ValueError(f"loop fade must be 0 to 100000, got {loop_fade}")
    if speed <= 0:
        raise ValueError(f"speed must be above 0, got {speed}")
    if not 0 <= stabilize <= 1:
        raise ValueError(
            f"center stabilize must be between 0 and 1, got {stabilize}")
    if despike < 0:
        raise ValueError(f"spike repair cannot be negative, got {despike}")
    for label, value in (("foot lift", raise_by), ("floor level", floor),
                         ("center lift", center_lift),
                         ("spike repair", despike), ("ankle height", ankle_y)):
        if abs(value) > 10000:
            raise ValueError(f"{label} is out of range: {value}")
    if not 0.001 <= speed <= 1000:
        raise ValueError(f"speed must be between 0.001 and 1000, got {speed}")
    clean_cuts = []
    for cut in cuts:
        try:
            a, b = cut
        except (TypeError, ValueError):
            raise ValueError(f"bad cut section: {cut!r} (want (first, last))")
        if (isinstance(a, bool) or isinstance(b, bool)
                or not isinstance(a, int) or not isinstance(b, int)):
            raise ValueError(f"cut frames must be whole numbers, got {cut!r}")
        clean_cuts.append((min(a, b), max(a, b)))
    cuts = clean_cuts
    d, n, off, series, _, center_pos = read_vmd(src)
    frozen = frozen_frames(series, start, end, center_pos=center_pos) if remove_frozen else set()
    for a, b in cuts:  # hand-picked sections to cut out entirely
        frozen.update(range(max(a, start), min(b, end) + 1))
    kept = [f for f in range(start, end + 1) if f not in frozen]
    # Processed signal first: foot-lock and reach are computed
    # against the smoothed/despiked/loop-blended poses fix() will
    # emit, not the originals. Computing the correction from the
    # original height and adding it to the processed height
    # double-corrected a repaired dip.
    despiked = despiked_values(d, n, kept, despike) if despike else {}
    smoothed = smoothed_values(d, n, kept, smooth,
                               base=despiked) if smooth else {}
    loop_base = dict(despiked); loop_base.update(smoothed)
    loop_blend = _loop_blend_values(d, n, kept, loop_fade,
                                    base=loop_base) \
        if loop_fade else {}
    loop_fade = min(loop_fade, max(len(kept) - 1, 0))
    processed = _processed_poses(smoothed, despiked, loop_blend)
    # center stabilization: pull slow sideways drift toward a rolling
    # median of the center x/z (Kinect skeleton wanders in place)
    center_adj = _center_stabilize_adj(center_pos, kept, stabilize)
    if center_adj:
        center_recs = _bone_records(d, n, {"センター"}).get(
            "センター", {})
        for f, (dx, dz) in center_adj.items():
            if ("センター", f) in processed:
                pos, quat = processed[("センター", f)]
            elif f in center_recs:
                pos, quat = center_recs[f]
            else:
                continue
            processed[("センター", f)] = (
                (pos[0] + dx, pos[1], pos[2] + dz), quat)
    ik_floor = _dynamic_ik_floor(floor, foot) if dynamic else floor
    adj = foot_lock_adjustments(d, n, kept, raise_by, ankle_y,
                                foot, processed=processed,
                                ik_floor=ik_floor) \
        if dynamic else {}
    # Foot-lock can only plant a foot the leg can reach. If the
    # captured body sits too high for the model's legs, drop the
    # whole body by the reach deficit or the soles hover no
    # matter what the IK target says. The user's center lift
    # adds on top (net = center_lift - deficit); it is never
    # silently cancelled by the drop.
    center_drop = 0.0
    if dynamic and foot:
        needed = reach_center_drop(d, n, kept, raise_by, ankle_y,
                                   foot, processed=processed)
        center_drop = needed
    center_lift = center_lift - center_drop
    # (ik_floor, computed above: with foot-lock on, a positive
    # floor level would clamp a planted foot back up and leave
    # it hovering; the clamp also allows the negative offset a
    # rest sole above the floor needs, see _dynamic_ik_floor.)
    remap = {f: math.floor(i / speed + 0.5)
             for i, f in enumerate(kept)}
    if remap and max(remap.values()) > 4294967295:
        raise ValueError("output frame numbers overflow the VMD format; "
                         "raise the speed or trim the range")
    # Thinning keeps every Nth kept frame but leaves the frame numbers
    # spaced out, so timing is unchanged and MMD interpolates the gaps.
    emitted = {f for i, f in enumerate(kept)
               if thin <= 1 or i % thin == 0 or i == len(kept) - 1}
    if thin > 1:
        # segment first/last frames always emit, or MMD
        # interpolates across the cut splice for thin-1 frames
        seg = _segments(kept)
        for i, f in enumerate(kept):
            if i == 0 or seg[f] != seg[kept[i - 1]]:
                emitted.add(f)
            if i == len(kept) - 1 or seg[f] != seg[kept[i + 1]]:
                emitted.add(f)
    if smart_thin and thin > 1:
        # keep local peaks/valleys of body and foot height so thinning
        # does not shave the top off a hop or a step
        for name in ("センター", "左足ＩＫ", "右足ＩＫ"):
            vals = [(f, series[name][f]) for f in kept if f in series[name]]
            for i in range(1, len(vals) - 1):
                a, b, c = vals[i - 1][1], vals[i][1], vals[i + 1][1]
                if (b - a) * (c - b) < 0 and abs(b - a) > 0.05 and abs(c - b) > 0.05:
                    emitted.add(vals[i][0])
    # Thinning must not delete a bone outright: a bone whose only
    # keyframes land on thinned-out frames (a hair bone keyed once,
    # say) used to vanish from the output. Keep its first frame.
    if thin > 1:
        emitted_bones, first_frame = set(), {}
        pos = 54
        for _ in range(n):
            rec = d[pos:pos + 111]; pos += 111
            frame, = struct.unpack_from("<I", rec, 15)
            if frame < start or frame > end or frame in frozen:
                continue
            name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
            if frame in emitted:
                emitted_bones.add(name)
            elif name not in first_frame:
                first_frame[name] = frame
        for name, frame in first_frame.items():
            if name not in emitted_bones:
                emitted.add(frame)
    # Bones with no emitted keyframe still need one, or MMD loses
    # their pose. Kinect exports put the whole model bone list at
    # frame 0, so trimming the start used to drop hundreds of bones;
    # the same applied to bones keyed only inside a cut/frozen
    # section. Carry each such bone's last keyframe at or before End
    # in at frame 0.
    present, carry, carry_frame, emitted_counts = set(), {}, {}, {}
    pos = 54
    for _ in range(n):
        rec = d[pos:pos + 111]; pos += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        frame, = struct.unpack_from("<I", rec, 15)
        if start <= frame <= end and frame not in frozen and frame in emitted:
            present.add(name)
            emitted_counts[name] = emitted_counts.get(name, 0) + 1
        elif frame <= end:
            if name not in carry or frame >= carry_frame[name]:
                carry[name] = rec
                carry_frame[name] = frame
    carry = {k: v for k, v in carry.items() if k not in present}
    if strip_single:
        # drop bones that would have exactly one keyframe in the
        # output (the frame-0 model list, lone keys). Smaller file,
        # but those bones return to rest pose. Counted on the output,
        # not the input: a bone keyed twice outside the kept range
        # and once inside is single where it matters.
        single = {k for k, v in emitted_counts.items() if v <= 1}
        single.update(carry)
        carry = {}
    else:
        single = set()
    header = bytearray(d[:50])
    if model_name:
        # truncate by whole characters: slicing the encoded bytes
        # could split a multibyte character and corrupt the header
        encoded = b""
        for ch in model_name:
            piece = ch.encode("shift_jis", "replace")
            if len(encoded) + len(piece) > 19:
                break
            encoded += piece
        header[30:50] = encoded + b"\0" * (20 - len(encoded))
    pos = 54
    out = []
    for _ in range(n):
        rec = bytearray(d[pos:pos + 111])
        pos += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        frame, = struct.unpack_from("<I", rec, 15)
        if name in single or frame < start or frame > end or frame in frozen or frame not in emitted:
            continue
        struct.pack_into("<I", rec, 15, remap[frame])
        if (name, frame) in despiked:
            sx, sy, sz, qx, qy, qz, qw = despiked[(name, frame)]
            struct.pack_into("<3f", rec, 19, sx, sy, sz)
            struct.pack_into("<4f", rec, 31, qx, qy, qz, qw)
        if (name, frame) in smoothed:
            sx, sy, sz, qx, qy, qz, qw = smoothed[(name, frame)]
            struct.pack_into("<3f", rec, 19, sx, sy, sz)
            struct.pack_into("<4f", rec, 31, qx, qy, qz, qw)
        if (name, frame) in loop_blend:
            sx, sy, sz, qx, qy, qz, qw = loop_blend[(name, frame)]
            struct.pack_into("<3f", rec, 19, sx, sy, sz)
            struct.pack_into("<4f", rec, 31, qx, qy, qz, qw)
        if name in ("左足ＩＫ", "右足ＩＫ"):
            x, y, z = struct.unpack_from("<3f", rec, 19)
            dx, dz = adj.get((name, frame, "xz"), (0.0, 0.0))
            struct.pack_into("<3f", rec, 19, x + dx,
                             max(y + raise_by + adj.get((name, frame), 0.0), ik_floor), z + dz)
        elif name == "センター":
            x, y, z = struct.unpack_from("<3f", rec, 19)
            dx, dz = center_adj.get(frame, (0.0, 0.0))
            struct.pack_into("<3f", rec, 19, x + dx, y + center_lift, z + dz)
        if mirror:
            rec = mirrored(rec)
        # never write NaN/inf or a zero quaternion into the output:
        # MMD renders those as a vanished/exploded bone
        px, py, pz = struct.unpack_from("<3f", rec, 19)
        if not all(math.isfinite(v) for v in (px, py, pz)):
            struct.pack_into("<3f", rec, 19,
                             px if math.isfinite(px) else 0.0,
                             py if math.isfinite(py) else 0.0,
                             pz if math.isfinite(pz) else 0.0)
        quat = struct.unpack_from("<4f", rec, 31)
        qnorm = math.sqrt(sum(v * v for v in quat)) \
            if all(math.isfinite(v) for v in quat) else 0.0
        if not qnorm:
            struct.pack_into("<4f", rec, 31, 0.0, 0.0, 0.0, 1.0)
        elif not 0.99 <= qnorm <= 1.01:
            # badly non-unit rotation: normalize it rather than
            # writing a scaled quaternion MMD may misread
            struct.pack_into("<4f", rec, 31, *_clean_quat(quat))
        if linear_interp:
            # MMD linear interpolation curve: control points (20,20)
            # and (107,107) on every axis
            rec[47:111] = bytes([20, 20, 107, 107]) * 16
        out.append(bytes(rec))
    for name, rec in carry.items():
        rec = bytearray(rec)
        struct.pack_into("<I", rec, 15, 0)
        if name in ("左足ＩＫ", "右足ＩＫ"):
            x, y, z = struct.unpack_from("<3f", rec, 19)
            struct.pack_into("<3f", rec, 19, x, max(y + raise_by, ik_floor), z)
        elif name == "センター":
            x, y, z = struct.unpack_from("<3f", rec, 19)
            dx, dz = center_adj.get(start, (0.0, 0.0))
            struct.pack_into("<3f", rec, 19, x + dx, y + center_lift, z + dz)
        if mirror:
            rec = mirrored(rec)
        px, py, pz = struct.unpack_from("<3f", rec, 19)
        if not all(math.isfinite(v) for v in (px, py, pz)):
            struct.pack_into("<3f", rec, 19,
                             px if math.isfinite(px) else 0.0,
                             py if math.isfinite(py) else 0.0,
                             pz if math.isfinite(pz) else 0.0)
        quat = struct.unpack_from("<4f", rec, 31)
        qnorm = math.sqrt(sum(v * v for v in quat)) \
            if all(math.isfinite(v) for v in quat) else 0.0
        if not qnorm:
            struct.pack_into("<4f", rec, 31, 0.0, 0.0, 0.0, 1.0)
        elif not 0.99 <= qnorm <= 1.01:
            # badly non-unit rotation: normalize it rather than
            # writing a scaled quaternion MMD may misread
            struct.pack_into("<4f", rec, 31, *_clean_quat(quat))
        if linear_interp:
            rec[47:111] = bytes([20, 20, 107, 107]) * 16
        out.insert(0, bytes(rec))
    # Duplicate bone+frame records (from the input, speed changes
    # rounding two frames together, or a carried bone colliding):
    # keep the last, matching how MMD resolves them.
    seen, deduped = set(), []
    for r in reversed(out):
        key = (r[:15], struct.unpack_from("<I", r, 15)[0])
        if key not in seen:
            seen.add(key); deduped.append(r)
    out = deduped[::-1]
    tail = _remap_tail(d[off:], start, end, frozen, remap, emitted, mirror)
    if tail is None:
        if start == 0 and not frozen and speed == 1 and thin <= 1 \
                and not mirror:
            tail = d[off:]  # timeline unchanged; keep the tail as-is
        else:
            raise ValueError(
                "the morph/camera section of this file does not parse, "
                "so its frame numbers cannot be shifted safely; "
                "save without trimming/cutting/speed/thinning, or "
                "re-export the motion from MMD")
    write_vmd_atomic(dst, header, out, tail)
    return len(out)


def same_path(a, b):
    """True if two paths name the same file, including through a
    symlink/hardlink or (on Windows) different letter case. Plain
    abspath comparison missed both, so the overwrite-original
    confirmation could be bypassed."""
    try:
        if os.path.exists(a) and os.path.exists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return os.path.normcase(os.path.abspath(a)) == \
        os.path.normcase(os.path.abspath(b))


def write_vmd_atomic(dst, header, records, tail):
    """Write to a temp file beside the destination, verify it
    re-parses, then replace. A crash mid-save cannot leave a
    half-written motion where the output (or original) was."""
    if os.path.islink(dst):
        # replacing the link itself would silently detach it from
        # its target; write through to the real file instead
        dst = os.path.realpath(dst)
    folder = os.path.dirname(os.path.abspath(dst))
    try:
        fd, tmp = tempfile.mkstemp(
            dir=folder, prefix=f".{os.path.basename(dst)}.", suffix=".tmp")
    except OSError as e:
        raise OSError(f"cannot write to {dst}: {e.strerror or e}")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(header)
            f.write(struct.pack("<I", len(records)))
            for r in records:
                f.write(r)
            f.write(tail)
        read_vmd(tmp)
        # mkstemp makes 0600; keep an overwritten file's mode,
        # new files get the usual 0666 & umask
        try:
            mode = os.stat(dst).st_mode & 0o777
        except OSError:
            umask = os.umask(0)
            os.umask(umask)
            mode = 0o666 & ~umask
        try:
            os.chmod(tmp, mode)
        except OSError:
            pass
        os.replace(tmp, dst)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise OSError(f"cannot write to {dst}: {e.strerror or e}")
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _swap_lr(name):
    name = name.replace("左", "\0").replace("右", "左") \
        .replace("\0", "右")
    # English morph names: WinkRight <-> Wink (bare name is the
    # left one in MMD convention), _Left_/_Right_, Left/Right
    # suffixes and prefixes
    if name.endswith("Right"):
        return name[:-5] or name
    if name.endswith("Left"):
        return name[:-4] + "Right"
    for a, b in (("_Left_", "_Right_"), ("_left_", "_right_"),
                 ("Left_", "Right_"), ("left_", "right_")):
        if a in name:
            return name.replace(a, b, 1)
        if b in name:
            return name.replace(b, a, 1)
    if name in ("Wink", "Wink2", "Wink_2"):
        return name + "Right"
    return name


def _encode_name(name, width):
    encoded = b""
    for ch in name:
        piece = ch.encode("shift_jis", "replace")
        if len(encoded) + len(piece) > width:
            break
        encoded += piece
    return encoded + b"\0" * (width - len(encoded))


def mirrored(rec):
    """Mirror one bone record left-right: swap 左/右 in the bone name,
    negate x position, and negate the y/z quaternion parts. Applying
    it twice returns the original record."""
    rec = bytearray(rec)
    name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
    rec[:15] = _encode_name(_swap_lr(name), 15)
    x, y, z = struct.unpack_from("<3f", rec, 19)
    struct.pack_into("<3f", rec, 19, -x or 0.0, y, z)
    qx, qy, qz, qw = struct.unpack_from("<4f", rec, 31)
    struct.pack_into("<4f", rec, 31, qx, -qy or 0.0, -qz or 0.0, qw)
    return rec


def contact_spans(series, start, end, raise_by, floor, exclude=()):
    """Frame spans where each foot is at planted height (offset near
    0 after lift/clamp), for drawing contact markers on the graph."""
    spans = {}
    for name in ("左足ＩＫ", "右足ＩＫ"):
        runs = []
        for f in sorted(series.get(name, {})):
            if f < start or f > end or f in exclude:
                continue
            v = max(series[name][f] + raise_by, floor)
            if v <= max(0.15, floor + 0.05):
                if runs and f - runs[-1][1] <= 2:
                    runs[-1][1] = f
                else:
                    runs.append([f, f])
        spans[name] = [(a, b) for a, b in runs if b - a >= 2]
    return spans


def motion_jitter(path, start=0, end=None):
    """Mean absolute second difference of arm/leg rotations. Kinect
    captures measure around 0.01; hand-keyed motion is far lower."""
    d, n, _, _, _, _ = read_vmd(path)  # validates header/length
    # bone records start at byte 54; read_vmd's third return value
    # is the offset AFTER them (the tail), and starting there made
    # this measure the morph/camera tail and always return 0, so
    # Auto smoothing never actually looked at the motion
    off = 54
    series = {}
    for _ in range(n):
        rec = d[off:off + 111]; off += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        if name not in ("左腕", "右腕", "左足", "右足"):
            continue
        frame, = struct.unpack_from("<I", rec, 15)
        if frame >= start and (end is None or frame <= end):
            quat = struct.unpack_from("<4f", rec, 31)
            if all(math.isfinite(v) for v in quat):
                series.setdefault(name, {})[frame] = quat
    total, count = 0.0, 0
    for frames in series.values():
        vals = [frames[f] for f in sorted(frames)]
        for i in range(1, len(vals) - 1):
            total += sum(abs(vals[i + 1][k] - 2 * vals[i][k] + vals[i - 1][k])
                         for k in range(4))
            count += 1
    return total / count if count else 0.0


def motion_stats(path):
    """Summary numbers for a motion file: frames, bones, tracked
    bones, frozen sections, foot heights, center travel."""
    d, n, off, series, last, center_pos = read_vmd(path)
    bones = set()
    counts = {}
    pos = 54
    for _ in range(n):
        rec = d[pos:pos + 111]; pos += 111
        name = rec[:15].split(b"\0")[0].decode("shift_jis", "replace")
        bones.add(name)
        counts[name] = counts.get(name, 0) + 1
    tracked = sorted(k for k, v in counts.items() if v > max(last, 1) * 0.5)
    frozen = frozen_frames(series, 0, last, center_pos=center_pos)
    ik = [y for name in ("左足ＩＫ", "右足ＩＫ")
          for y in series[name].values() if math.isfinite(y)]
    ik_sorted = sorted(ik)
    travel = 0.0
    frames = sorted(center_pos)
    for a, b in zip(frames, frames[1:]):
        if all(math.isfinite(center_pos[f][i]) for f in (a, b) for i in (0, 2)):
            travel += sum((center_pos[b][i] - center_pos[a][i]) ** 2
                          for i in (0, 2)) ** 0.5
    sections = split_tail(d[off:])
    has_tail = bool(sections and any(sections))
    frames = last + 1 if (n or has_tail) else 0
    return {
        "frames": frames, "seconds": round(frames / 30, 1),
        "bone_frames": n, "bones": len(bones), "tracked": tracked,
        "frozen_frames": len(frozen),
        "ik_median": round(ik_sorted[len(ik_sorted) // 2], 2) if ik else None,
        "ik_min": round(min(ik), 2) if ik else None,
        "center_travel": round(travel, 1),
        "file_bytes": len(d),
    }


def split_tail(tail):
    """Split a VMD tail into its five sections (morph, camera, light,
    self-shadow, IK display) as lists of raw records, or None."""
    sections = []
    pos = 0
    try:
        for rec_len in (23, 61, 28, 9):
            if pos == len(tail):
                sections.append([])
                continue
            count, = struct.unpack_from("<I", tail, pos); pos += 4
            recs = []
            for _ in range(count):
                rec = tail[pos:pos + rec_len]
                if len(rec) < rec_len:
                    return None
                pos += rec_len
                recs.append(bytes(rec))
            sections.append(recs)
        if pos == len(tail):
            sections.append([])
            return sections
        count, = struct.unpack_from("<I", tail, pos); pos += 4
        recs = []
        for _ in range(count):
            ik_count, = struct.unpack_from("<I", tail, pos + 5)
            rec_len = 9 + 21 * ik_count  # 20-byte name + enable flag
            rec = tail[pos:pos + rec_len]
            if len(rec) < rec_len:
                return None
            pos += rec_len
            recs.append(bytes(rec))
        sections.append(recs)
        return sections if pos == len(tail) else None
    except (struct.error, IndexError):
        return None


def merge_tails(base_tail, extra_tail, shift):
    """Base tail plus extra tail with its frame numbers shifted, so
    appended motions keep their morph/camera/light changes."""
    base = split_tail(base_tail)
    extra = split_tail(extra_tail)
    if base is None or extra is None:
        return base_tail
    out = bytearray()
    for idx, (base_recs, extra_recs) in enumerate(zip(base, extra)):
        shifted = []
        for rec in extra_recs:
            rec = bytearray(rec)
            frame_at = 15 if idx == 0 else 0
            frame, = struct.unpack_from("<I", rec, frame_at)
            if frame + shift > 4294967295:
                raise ValueError(
                    "appended frame numbers overflow the VMD format")
            struct.pack_into("<I", rec, frame_at, frame + shift)
            shifted.append(bytes(rec))
        merged = base_recs + shifted
        out += struct.pack("<I", len(merged)) + b"".join(merged)
    return bytes(out)


def append_motion(base_path, extra_path, dst):
    """Append one motion after another: extra's frames shift to start
    right after base's last frame, and the morph/camera/light/shadow/
    IK sections merge with the same shift. Returns bone frame count."""
    def records(path):
        _, _, _, _, last, _ = read_vmd(path)  # validates; tail-aware
        d = open(path, "rb").read()
        n, = struct.unpack_from("<I", d, 50)
        off = 54
        recs = []
        for _ in range(n):
            rec = bytearray(d[off:off + 111]); off += 111
            recs.append(rec)
        return d, recs, last, d[off:]
    base_d, base_recs, base_last, tail = records(base_path)
    _, extra_recs, extra_last, extra_tail = records(extra_path)
    # an empty base shifts by 0, not 1 (no phantom frame 0 gap); a
    # morph-only base shifts past its last morph frame
    base_empty = not base_recs and not (split_tail(tail) and any(split_tail(tail)))
    # extra may not start at frame 0 (trimmed export): normalize
    # by its first frame, bone or tail, so no dead gap opens
    extra_first = None
    for rec in extra_recs:
        f, = struct.unpack_from("<I", rec, 15)
        extra_first = f if extra_first is None else min(extra_first, f)
    sections = split_tail(extra_tail)
    if sections:
        for idx, recs in enumerate(sections):
            at = 15 if idx == 0 else 0
            for rec in recs:
                f, = struct.unpack_from("<I", rec, at)
                extra_first = f if extra_first is None \
                    else min(extra_first, f)
    shift = (0 if base_empty else base_last + 1) - (extra_first or 0)
    if extra_recs and extra_last + shift > 4294967295:
        raise ValueError("appended frame numbers overflow the VMD format")
    for label, t in (("first", tail), ("second", extra_tail)):
        if t and split_tail(t) is None:
            raise ValueError(
                f"the morph/camera section of the {label} file does "
                "not parse, so appending cannot shift it safely")
    out = list(base_recs)
    for rec in extra_recs:
        frame, = struct.unpack_from("<I", rec, 15)
        struct.pack_into("<I", rec, 15, frame + shift)
        out.append(rec)
    write_vmd_atomic(dst, base_d[:50], [bytes(r) for r in out],
                     merge_tails(tail, extra_tail, shift))
    return len(out)


def unique_path(path):
    """path, or path with (2), (3)... added if it already exists."""
    if not os.path.lexists(path):
        return path
    root, ext = os.path.splitext(path)
    i = 2
    while os.path.lexists(f"{root} ({i}){ext}"):
        i += 1
    return f"{root} ({i}){ext}"


def sanitize_model_name(name):
    """Filesystem-safe model tag for default output names, or "".
    Accepts a model path or plain name: "Miku Honey Whip Crime
    v1.21.pmx" -> "Miku_Honey_Whip_Crime". Spaces become
    underscores, Windows-illegal characters are dropped, trailing
    version/_EN suffixes are trimmed, length capped at 48."""
    if not name:
        return ""
    stem = os.path.splitext(os.path.basename(str(name)))[0]
    # Drop trailing version tags (v1.21, _v2) and _EN markers;
    # they say nothing about which model the motion was tuned
    # for. A bare trailing number is part of the name ("Model
    # 39", "Miku_2024") and stays.
    changed = True
    while changed:
        changed = False
        for sep in ("_", "-", " "):
            head, found, tail = stem.rpartition(sep)
            if not found or not head:
                continue
            t = tail.lower()
            if t == "en" or (t.startswith("v") and len(t) > 1
                             and t[1:].replace(".", "").isdigit()):
                stem, changed = head, True
                break
    out = []
    for ch in stem:
        if ch.isspace():
            out.append("_")
        elif ch in '<>:"/\\|?*' or ord(ch) < 32 or ord(ch) == 127 \
                or unicodedata.category(ch) in ("Cc", "Cf"):
            # DEL and bidi/format controls (U+202E and friends)
            # have no place in a filename tag
            continue
        else:
            out.append(ch)
    tag = "".join(out).strip("._-")
    while "__" in tag:
        tag = tag.replace("__", "_")
    return tag[:48].strip("._-")


def default_output_path(src, model_name=None):
    """<name>_fixed.vmd, or <name>_fixed_<Model>.vmd when a model
    is loaded, so a motion tuned for one model says so in its
    filename (Ryan: made for R1N4, works for Honey Whip)."""
    root, ext = os.path.splitext(src)
    tag = sanitize_model_name(model_name)
    suffix = "_fixed_" + tag if tag else "_fixed"
    ext = ext or ".vmd"
    # cap the whole basename: a very long source name plus the
    # model tag used to exceed filesystem limits and fail batch
    folder, stem = os.path.split(root)
    budget = 200 - len(suffix.encode("utf-8")) - len(ext.encode("utf-8"))
    while len(stem.encode("utf-8")) > budget and stem:
        stem = stem[:-1]
    return unique_path(os.path.join(folder, stem + suffix + ext))


def batch_fix(paths, start, end, raise_by, floor,
              output_model_name=None, **kw):
    """Clean several files with the same settings. Each output lands
    next to its source as <name>_fixed.vmd (or
    <name>_fixed_<Model>.vmd with a model loaded); originals are
    never overwritten. End frame None means each file's full length (the
    GUI passes that when End still sits at the loaded file's end, so
    longer files are not silently truncated to it); a numeric End is
    clamped to each file's length.
    Returns [(source, output_or_None, frames_or_error), ...]."""
    results = []
    for src in paths:
        try:
            _, _, _, _, last, _ = read_vmd(src)
            dst = default_output_path(src, output_model_name)
            file_end = last if end is None else min(end, last)
            if start > file_end:
                raise ValueError(
                    f"start frame {start} is past this file's end ({last})")
            n = fix(src, dst, start, file_end,
                    raise_by, floor, **kw)
            results.append((src, dst, n))
        except Exception as e:
            results.append((src, None, str(e)))
    return results


def _barefoot_morphs(morphs):
    """Pick the morph(s) that take the shoes/boots off, from a
    parsed PMX morph list [(jp, en, panel, type, offsets)].
    Returns (main_index, companion_index): the shoes-off/barefoot
    morph (a group morph when the model has one), plus a separate
    barefoot-height bone morph when it is not already part of the
    group (Honey Whip keeps "Barefoot height" separate from
    "Boots off"; R1N4 folds its position adjustment into
    "Shoesoff"). Stockings/socks morphs never count."""
    strong = ("barefoot", "素足", "裸足", "shoesoff", "shoes off",
              "shoe off", "bootsoff", "boots off", "boot off",
              "靴消し", "ブーツ消し", "靴off", "ブーツoff",
              "靴を脱", "ブーツを脱")
    weak = ("shoes", "boots", "heels", "sandals", "sneakers",
            "pumps", "footwear", "靴", "ブーツ", "ヒール",
            "サンダル", "スニーカー")
    def names(m):
        return (m[0] + " " + m[1]).lower()
    def is_height(m):
        return m[3] == 2 and _height_rank(m) > 0
    def _height_rank(m):
        """Explicit barefoot-height companions outrank a generic
        position adjustment, wherever each sits in the list."""
        text = names(m)
        if any(k in text for k in ("barefoot height", "靴のない高さ",
                                   "素足の高さ", "裸足の高さ")):
            return 100
        if "barefoot" in text and any(
                k in text for k in ("height", "position", "高さ",
                                    "位置")):
            return 90
        if any(k in text for k in ("位置調整", "height adjustment",
                                   "position adjustment",
                                   "position", "height")) and any(
                k in text for k in ("barefoot", "shoe", "boot",
                                    "素足", "裸足", "靴", "ブーツ")):
            return 50
        return 0
    def score(i):
        m = morphs[i]
        text = names(m)
        strong_hit = any(k in text for k in strong)
        # "Shoes on" / "Boots on" is the opposite toggle: never
        # the shoes-off morph unless it also says off somewhere
        if any(k in text for k in ("shoes on", "boots on",
                                   "shoe on", "boot on",
                                   "靴あり", "靴表示", "ブーツあり",
                                   "ブーツ表示")) and not any(
                k in text for k in ("off", "消し", "脱")):
            return -1
        # Stockings/socks never count on their own, but an
        # explicit barefoot morph that also removes socks
        # ("Barefoot (socks too)") is still the barefoot morph.
        if any(k in text for k in ("stocking", "sock", "靴下",
                                   "ソックス")) and not strong_hit:
            return -1
        # "Boots color" / "Barefoot color" recolor, they do not
        # take anything off.
        if any(k in text for k in ("color", "colour", "カラー",
                                   "色替え", "靴色", "ブーツ色")) \
                and not any(k in text for k in
                            ("off", "消し", "脱")):
            return -1
        if is_height(m):
            return -1  # companion only, never the main morph
        if strong_hit:
            base = 100
        elif any(k in text for k in weak):
            base = 40
        else:
            return -1
        if m[3] == 0:
            base += 30  # group morph: the user-facing toggle
        elif m[3] in (1, 8):
            base += 10  # vertex/material part of the change
        if m[2] == 4:
            base += 5  # "Other" panel: where costume morphs live
        return base
    ranked = sorted((score(i) for i in range(len(morphs))),
                    reverse=True)
    if not ranked or ranked[0] < 0:
        return None, None
    main = max(range(len(morphs)), key=score)
    # morphs already pulled in by a group main need no companion
    inside, stack = set(), [main]
    while stack:
        i = stack.pop()
        if i in inside or not (0 <= i < len(morphs)):
            continue
        inside.add(i)
        if morphs[i][3] == 0:
            stack.extend(sub for sub, _ in morphs[i][4])
    companion = None
    best_rank = 0
    for i, m in enumerate(morphs):
        if i not in inside and is_height(m) \
                and _height_rank(m) > best_rank:
            companion = i
            best_rank = _height_rank(m)
    return main, companion


def read_pmx_foot(path, barefoot=False):
    """Foot geometry from a .pmx model (rest pose), or None if the
    file is not a PMX model or has no ankle bones: ankle height,
    sole height and heel/toe extents from the actual vertices,
    leg reach (thigh + shin), IK rest positions, and the bone
    chain from the root to each hip for forward kinematics.
    With barefoot=True the model's shoes-off/barefoot morph is
    applied at 1.0 first (vertex offsets, hidden shoe materials
    excluded, companion height-morph shift folded into the sole),
    because shoe sole/heel thickness is baked into the rest
    geometry and would leave bare feet hovering. When no such
    morph exists a plain sole-thickness estimate is used instead;
    either way foot["barefoot_note"] says which path was taken.
    A truncated or corrupt PMX raises ValueError with a plain
    message instead of a struct/IndexError traceback."""
    d = open(path, "rb").read()
    if d[:4] != b"PMX ":
        return None
    try:
        if len(d) < 17:
            raise ValueError("file ends inside the PMX header")
        g = list(d[9:17])  # encoding, addUV, index sizes...
        if g[0] not in (0, 1) or g[1] > 4 or any(
                v not in (1, 2, 4) for v in g[2:8]):
            raise ValueError("unrecognized PMX header settings")
        vidx, tidx, midx, bidx, moidx, ridx = g[2:8]
        off = [17]
        def need(count):
            if count < 0 or off[0] + count > len(d):
                raise ValueError("file ends early")
        def text():
            need(4)
            ln, = struct.unpack_from("<i", d, off[0]); off[0] += 4
            if ln < 0 or ln > 1_000_000:
                raise ValueError("implausible text length")
            need(ln)
            t = d[off[0]:off[0] + ln].decode(
                "utf-16-le" if g[0] == 0 else "utf-8", "replace")
            off[0] += ln
            return t
        def count():
            need(4)
            v, = struct.unpack_from("<i", d, off[0]); off[0] += 4
            if v < 0 or v > 10_000_000:
                raise ValueError("implausible record count")
            return v
        def skip(count_bytes):
            need(count_bytes)
            off[0] += count_bytes
        def index(size):
            need(size)
            v, = struct.unpack_from(
                {1: "<b", 2: "<h", 4: "<i"}[size], d, off[0])
            off[0] += size
            return v
        for _ in range(4):
            text()
        verts = []
        for _ in range(count()):  # vertices: keep positions for the sole
            need(12)
            verts.append(struct.unpack_from("<3f", d, off[0]))
            skip(32 + 16 * g[1])  # addUV entries are vec4
            need(1)
            wt = d[off[0]]; off[0] += 1
            if wt not in (0, 1, 2, 3, 4):
                raise ValueError("unknown vertex weight type")
            skip({0: bidx, 1: 2 * bidx + 4, 2: 4 * bidx + 16,
                  3: 2 * bidx + 40, 4: 4 * bidx + 16}[wt] + 4)
        nfaces = count()
        need(nfaces * vidx)
        faces = [index(vidx) for _ in range(nfaces)]
        for _ in range(count()):
            text()  # textures
        mat_faces = []  # face-index count per material, in order
        for _ in range(count()):  # materials
            text(); text()
            skip(16 + 12 + 4 + 12 + 1 + 16 + 4 + 2 * tidx + 1)
            need(1)
            toon = d[off[0]]; off[0] += 1
            skip(1 if toon else tidx)
            text(); mat_faces.append(count())
        bones = []  # (name, rest pos, parent, grant parent, ratio, move)
        for _ in range(count()):  # bones
            name = text(); text()
            need(12)
            pos = struct.unpack_from("<3f", d, off[0])
            skip(12)
            parent = index(bidx)
            skip(4)
            need(2)
            flags, = struct.unpack_from("<H", d, off[0]); off[0] += 2
            skip(bidx if flags & 0x0001 else 12)
            grant, ratio, grant_move = None, 0.0, False
            if flags & 0x0100 or flags & 0x0200:
                grant = index(bidx)
                need(4)
                ratio, = struct.unpack_from("<f", d, off[0]); off[0] += 4
                grant_move = bool(flags & 0x0200) and not flags & 0x0100
            if flags & 0x0400:
                skip(12)
            if flags & 0x0800:
                skip(24)
            if flags & 0x2000:
                skip(4)
            if flags & 0x0020:
                skip(bidx + 8)
                for _ in range(count()):
                    skip(bidx)
                    need(1)
                    has_limits = d[off[0]]
                    skip(1)
                    if has_limits:
                        skip(24)
            bones.append((name, pos, parent, grant, ratio, grant_move))
        morphs = []  # (jp name, en name, panel, type, offsets)
        for _ in range(count()):
            jp_name, en_name = text(), text()
            need(2)
            panel, mtype = d[off[0]], d[off[0] + 1]; off[0] += 2
            offsets = []
            for _ in range(count()):
                if mtype == 0:  # group: morph + ratio
                    sub = index(moidx)
                    need(4)
                    ratio, = struct.unpack_from("<f", d, off[0])
                    off[0] += 4
                    offsets.append((sub, ratio))
                elif mtype == 1:  # vertex: index + xyz offset
                    vi = index(vidx)
                    need(12)
                    offsets.append(
                        (vi, struct.unpack_from("<3f", d, off[0])))
                    off[0] += 12
                elif mtype == 2:  # bone: index + pos + quat
                    bi = index(bidx)
                    need(28)
                    offsets.append(
                        (bi, struct.unpack_from("<3f", d, off[0]),
                         struct.unpack_from("<4f", d, off[0] + 12)))
                    off[0] += 28
                elif mtype in (3, 4, 5, 6, 7):  # UV offsets
                    index(vidx); skip(16)
                elif mtype == 8:  # material: index + op + factors
                    mi = index(midx)
                    need(1 + 28 * 4)
                    op = d[off[0]]; off[0] += 1
                    vals = struct.unpack_from("<28f", d, off[0])
                    off[0] += 28 * 4
                    offsets.append((mi, op, vals))
                elif mtype == 9:  # flip: morph + ratio
                    mi = index(moidx)
                    need(4)
                    ratio, = struct.unpack_from("<f", d, off[0])
                    off[0] += 4
                    offsets.append((mi, ratio))
                elif mtype == 10:  # impulse: rigid + local + vecs
                    index(ridx); skip(1 + 24)
                else:
                    raise ValueError("unknown morph type")
            morphs.append((jp_name, en_name, panel, mtype, offsets))
    except ValueError as e:
        raise ValueError(
            f"that PMX model file looks truncated or corrupt ({e})")
    except (struct.error, IndexError, KeyError, OverflowError):
        raise ValueError("that PMX model file looks truncated or corrupt")
    by_name = {}
    for i, bone in enumerate(bones):
        by_name.setdefault(bone[0], i)
    ankles = [bones[by_name[s + "足首"]][1] for s in ("左", "右")
              if s + "足首" in by_name]
    if not ankles:
        return None
    ankle_y = sum(p[1] for p in ankles) / len(ankles)
    if not math.isfinite(ankle_y):
        return None
    # Barefoot: apply the shoes-off morph at 1.0 before measuring
    # the sole. Vertex offsets reshape the foot, material morphs
    # hide the shoe/boot meshes (excluded below), and a height
    # bone morph shifts the root/IK parents in MMD, so its Y
    # shift folds into the effective sole height.
    barefoot_morph, barefoot_note = "", ""
    barefoot_estimated = False
    barefoot_height = False
    sole_shift, hidden_verts = 0.0, set()
    if barefoot:
        main, companion = _barefoot_morphs(morphs)
        if main is None:
            barefoot_estimated = True
        else:
            verts = [list(v) for v in verts]
            mat_verts, start = [], 0
            for fc in mat_faces:
                mat_verts.append(set(faces[start:start + fc]))
                start += fc
            bone_shifts = {}
            def apply_morph(i, ratio, stack=()):
                # stack is the ancestor chain: cycles stop, but a
                # sub-morph reached twice (diamond, or listed twice
                # in a group) accumulates like MMD does
                if i in stack or not (0 <= i < len(morphs)):
                    return
                _, _, _, mtype, offsets = morphs[i]
                if mtype in (0, 9):  # group / flip
                    for sub, sub_ratio in offsets:
                        apply_morph(sub, ratio * sub_ratio,
                                    stack + (i,))
                elif mtype == 1:
                    for vi, xyz in offsets:
                        if 0 <= vi < len(verts) and all(
                                math.isfinite(c) for c in xyz):
                            for axis in range(3):
                                verts[vi][axis] += xyz[axis] * ratio
                elif mtype == 8:
                    for mi, op, vals in offsets:
                        # diffuse alpha driven to 0 hides the mesh
                        hidden = (op == 0 and vals[3] == 0) or \
                            (op == 1 and vals[3] <= -1)
                        if hidden and 0 <= mi < len(mat_verts):
                            hidden_verts.update(mat_verts[mi])
                elif mtype == 2:
                    for bi, pos, _quat in offsets:
                        if 0 <= bi < len(bones) and \
                                math.isfinite(pos[1]):
                            name = bones[bi][0]
                            bone_shifts[name] = \
                                bone_shifts.get(name, 0.0) \
                                + pos[1] * ratio
            apply_morph(main, 1.0)
            used = [morphs[main][1] or morphs[main][0]]
            if companion is not None:
                apply_morph(companion, 1.0)
                used.append(morphs[companion][1]
                            or morphs[companion][0])
            ik_shift = [v for k, v in bone_shifts.items()
                        if "ＩＫ親" in k or "IK親" in k
                        or k in ("左足ＩＫ", "右足ＩＫ")]
            if ik_shift or "全ての親" in bone_shifts:
                sole_shift = bone_shifts.get("全ての親", 0.0) + \
                    (sum(ik_shift) / len(ik_shift) if ik_shift else 0.0)
            elif "センター" in bone_shifts:
                sole_shift = bone_shifts["センター"]
            barefoot_height = companion is not None or \
                abs(sole_shift) > 1e-6
            barefoot_morph = " + ".join(used)
            barefoot_note = (
                f"barefoot via '{barefoot_morph}' morph"
                + ("s" if len(used) > 1 else "")
                + " — enable "
                + ("them" if len(used) > 1 else "it")
                + " in MMD too")
            verts = [tuple(v) for v in verts]
    # sole geometry from vertices near each ankle, below it
    sole_ys, heel_dzs, toe_dzs = [], [], []
    for side in ("左", "右"):
        if side + "足首" not in by_name:
            continue
        ax, ay, az = bones[by_name[side + "足首"]][1]
        toe_z = bones[by_name[side + "つま先"]][1][2] \
            if side + "つま先" in by_name else az - 1.5
        near = [v for i, v in enumerate(verts)
                if i not in hidden_verts
                and v[1] < ay and abs(v[0] - ax) < 1.0
                and min(toe_z, az) - 0.7 < v[2] < max(toe_z, az) + 0.7
                and all(math.isfinite(c) for c in v)]
        if not near:
            continue
        sole_y = min(v[1] for v in near)
        band = [v for v in near if v[1] < sole_y + 0.25]
        sole_ys.append(sole_y)
        heel_dzs.append(max(v[2] for v in band) - az)
        toe_dzs.append(min(v[2] for v in band) - az)
    if sole_ys:
        sole_y = sum(sole_ys) / len(sole_ys)
        heel_dz = sum(heel_dzs) / len(heel_dzs)
        toe_dz = sum(toe_dzs) / len(toe_dzs)
    else:  # no usable vertices: assume the sole rests on the floor
        sole_y, heel_dz, toe_dz = 0.0, 0.35, -1.5
    if barefoot:
        if barefoot_estimated:
            # no shoes-off morph in the model: assume a typical
            # shoe sole/heel thickness comes off the foot level
            raise_est = min(0.30, max(0.0, ankle_y - 0.45 - sole_y))
            sole_y += raise_est
            barefoot_note = ("barefoot estimated (no shoes-off "
                             "morph in this model; sole raised "
                             f"{raise_est:.2f})")
        else:
            sole_y += sole_shift
    # leg reach and hip chains, when the leg bones are present
    reach, chains, ik_rest = None, {}, {}
    for side in ("左", "右"):
        names = [side + s for s in ("足", "ひざ", "足首", "足ＩＫ")]
        if not all(nm in by_name for nm in names):
            continue
        leg, knee, ankle, ik = (bones[by_name[nm]][1] for nm in names)
        reach = math.dist(leg, knee) + math.dist(knee, ankle)
        if not math.isfinite(reach):
            reach = None
            continue
        ik_rest[side] = ik
        chain, i, seen = [], by_name[side + "足"], set()
        while 0 <= i < len(bones) and i not in seen:
            seen.add(i)
            name, pos, parent, grant, ratio, grant_move = bones[i]
            grant_name = bones[grant][0] if grant is not None \
                and 0 <= grant < len(bones) else None
            chain.append((name, pos, grant_name,
                          ratio if math.isfinite(ratio) else 0.0,
                          grant_move))
            i = parent
        chains[side] = chain[::-1]
    if len(chains) < 2:
        reach, chains, ik_rest = None, {}, {}
    return {"ankle_y": ankle_y, "sole_y": sole_y,
            "heel_dz": heel_dz, "toe_dz": toe_dz,
            "reach": reach, "chains": chains, "ik_rest": ik_rest,
            "barefoot": bool(barefoot),
            "barefoot_morph": barefoot_morph,
            "barefoot_note": barefoot_note,
            "barefoot_estimated": barefoot_estimated,
            "barefoot_height_correction": barefoot_height}


def read_pmx_ankle(path, barefoot=False):
    """Ankle bone height in a .pmx model (rest pose), or None."""
    foot = read_pmx_foot(path, barefoot=barefoot)
    return foot["ankle_y"] if foot else None

def barefoot_guidance(foot, lang="en"):
    """What to tell the user when Barefoot mode is on.

    Ryan's rule: Barefoot mode is only for models that do NOT
    already fix their own height when barefoot in MMD. When
    detection found morphs (including a height companion, whose
    shift is already folded into the sole measurement), the
    wording names exactly those morphs: enable them in MMD and
    add no extra height fix, or the correction applies twice."""
    morph = (foot or {}).get("barefoot_morph", "")
    if lang == "ja":
        if morph and foot.get("barefoot_height_correction"):
            return (f"裸足モードは「{morph}」(モデルの高さ補正を含む) "
                    "を計算済みです。MMD でもそのモーフだけを有効にし、"
                    "追加の高さ補正はしないでください(二重に適用されます)。"
                    "モデルの高さ補正モーフを MMD で使わない場合は、"
                    "裸足モードをオフにしてください。")
        if morph:
            return (f"裸足モードは「{morph}」を計算済みです。"
                    "MMD でも有効にしてください。裸足モードは、モデルが "
                    "MMD で裸足時の高さを自分で補正しない場合だけ"
                    "使ってください。補正するモデルでその補正を使う場合は、"
                    "裸足モードをオフにしてください(二重に適用されます)。")
        return ("裸足モードは、モデルが MMD で裸足時の高さを自分で"
                "補正しない場合だけ有効にしてください。高さ補正モーフが"
                "内蔵されていて MMD で使う場合は、裸足モードをオフに"
                "してください(二重に適用されます)。")
    if morph and foot.get("barefoot_height_correction"):
        return (f"Barefoot mode counted '{morph}' (including the "
                "model's height correction). Enable exactly those "
                "morphs in MMD and add no extra height fix, or the "
                "correction applies twice. If you will not use the "
                "model's height-correction morph in MMD, turn "
                "Barefoot mode OFF.")
    if morph:
        return (f"Barefoot mode counted '{morph}'. Enable it in "
                "MMD. Only use Barefoot mode if the model does not "
                "separately fix its own barefoot height in MMD; if "
                "it does and you use that correction, leave "
                "Barefoot mode OFF or the height correction "
                "applies twice.")
    return ("Only turn Barefoot mode on if the model does NOT "
            "already fix its own height when barefoot in MMD. If "
            "the model has a built-in barefoot height-correction "
            "morph and you use it in MMD, leave Barefoot mode OFF, "
            "or the height correction applies twice.")

JA = {
    "Open motion (.vmd)…": "モーションを開く (.vmd)…",
    "Open model (.pmx)…": "モデルを開く (.pmx)…",
    "No model loaded": "モデル未読み込み",
    "Start frame": "開始フレーム", "End frame": "終了フレーム",
    "Foot lift": "足の高さ補正", "Floor level": "床レベル",
    "Smoothing (0 = off)": "スムージング (0 = オフ)",
    "Smoothing": "スムージング",
    "Keep every Nth frame": "Nフレームごとに保持",
    "Spike repair": "スパイク修正",
    "Keep every Nth frame (1 = all)": "Nフレームごとに保持 (1 = 全て)",
    "Center lift": "センター補正", "Speed (1 = original)": "速度 (1 = 元の速度)",
    "Center stabilize (0 = off)": "センター安定化 (0 = オフ)",
    "Loop fade frames (0 = off)": "ループ補間フレーム (0 = オフ)",
    "Remove frozen sections": "静止区間を削除",
    "Mirror left-right": "左右反転",
    "Linear interpolation": "線形補間",
    "Dynamic foot-lock (needs model; overrides positive floor level)":
        "動的フットロック (モデル必要)",
    "Show guide": "ガイドを表示", "Auto (all)": "自動 (全て)",
    "Settings…": "設定…", "Write settings note": "設定メモを保存",
    "Write a settings note (.txt) beside each saved motion":
        "保存したモーションの横に設定メモ (.txt) を保存",
    "Cut section: frames": "区間カット: フレーム", "to": "〜",
    "Add cut": "カット追加", "Remove selected": "選択を削除",
    "Undo": "元に戻す", "Preset:": "プリセット:",
    "Save preset…": "プリセット保存…", "Delete preset": "プリセット削除",
    "Save cleaned motion…": "修正モーションを保存…",
    "Batch clean…": "一括修正…", "Motion stats…": "モーション情報…", "Auto": "自動",
    "Open a motion file to begin.": "モーションファイルを開いてください。",
    "No feet under the floor.": "床下に沈む足はありません。",
    "Language: English": "言語: 日本語",
    "Spike repair (0 = off)": "スパイク修正 (0 = オフ)",
    "Strip single-keyframe bones": "単一キーのボーンを削除",
    "Easy mode": "簡単モード", "Barefoot": "裸足",
    "Don't show again": "今後表示しない",
    "Reset popup preferences": "ポップアップ設定をリセット",
    "Dismissed popups will show again.":
        "非表示にしたポップアップが再び表示されます。",
    "Show advanced controls": "詳細コントロールを表示",
    "1. Open a motion.  2. Run Auto (all) and check the values.  3. Save the cleaned motion.":
        "1. モーションを開く。 2. 自動 (全て) を実行して値を確認。 3. 修正モーションを保存。",
    "Advanced sliders, cuts, presets, and menus are hidden in Easy mode. Your settings are not changed.":
        "簡単モードでは詳細スライダー、カット、プリセット、メニューが非表示です。設定は変更されません。",
    "Apply": "適用", "Cancel": "キャンセル", "Save": "保存",
    "Settings": "設定", "Settings file:": "設定ファイル:",
    "Default foot lift": "デフォルトの足の高さ補正",
    "Default floor level": "デフォルトの床レベル",
    "Show graph guide": "グラフガイドを表示",
    "Suggested values. Edit any of them before applying:":
        "推奨値です。適用前に編集できます:",
    "No motion loaded": "モーション未読み込み",
    "Center height": "センターの高さ",
    "Left foot": "左足", "Right foot": "右足", "Floor": "床",
    "cut": "カット", "Auto end": "自動終了",
    "Flat center line: frozen or getting ready.\nTrim it with Start frame.":
        "平らなセンターライン: 静止中です。\n開始フレームで切り取ってください。",
    "Moving lines: the performance.": "動くライン: パフォーマンス中です。",
    "Center line drops: walking back to the PC.\nTrim it with End frame.":
        "センターラインの落下: PCへ戻っています。\n終了フレームで切り取ってください。",
    "Orange and blue lines are the feet. Below the teal line is under the floor.\n"
    "Foot lift raises the feet; floor level limits how far they sink.\n"
    "Shaded sections are removed when saving.":
        "オレンジと青のラインは足です。ティール色のラインより下は床下です。\n"
        "足の高さ補正で足を上げ、床レベルで沈み込みを制限します。\n"
        "影の区間は保存時に削除されます。",
}
EN = {v: k for k, v in JA.items()}


def _settings_path(win_folder, linux_folder):
    """Settings live where each OS expects app data: %APPDATA%\\<app
    folder>\\settings.json on Windows, $XDG_CONFIG_HOME/<app folder>/
    settings.json (default ~/.config) elsewhere."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Roaming")
        return os.path.join(base, win_folder, "settings.json")
    base = os.environ.get("XDG_CONFIG_HOME") or ""
    if not os.path.isabs(base):
        base = os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, linux_folder, "settings.json")


def _config_path():
    return _settings_path("Kinect VMD Polish", "kinect-vmd-polish")


CONFIG = _config_path()
# Previous settings locations, newest first: the app was called
# VMD Fixer before v1.63.0, and ~/.fix-vmd.json before v1.62.0.
# Either is migrated on first run and kept in place as a backup.
LEGACY_CONFIGS = [_settings_path("VMD Fixer", "vmd-fixer"),
                  os.path.join(os.path.expanduser("~"), ".fix-vmd.json")]
LEGACY_CONFIG = LEGACY_CONFIGS[-1]
# Factory defaults are zero (no change) for every adjustment.
# Speed and thinning stay 1 because 1 is their neutral (original
# speed / keep every frame); 0 would be invalid, not neutral.
DEFAULTS = {"raise": 0.0, "floor": 0.0, "guide": True, "easy_mode": False, "barefoot": False, "write_note": True, "smooth": 0,
            "thin": 1, "center_lift": 0.0, "speed": 1.0,
            "stabilize": 0.0, "loop_fade": 0, "despike": 0.0,
            "mirror": False, "smart_thin": False,
            "linear_interp": False, "strip_single": False,
            "rename_model": False, "auto_algorithm": "precise",
            "last_dir": "", "last_model": "", "presets": {}, "lang": "en", "theme": "light", "dark_theme": False, "recent": [], "recent_models": [], "last_output_dir": "",
            "width": 920, "height": 900, "dismissed_popups": {},
            "x": None, "y": None, "geometry_saved": False}


def _clean_preset(values):
    """Keep only known preset keys with sane types/ranges. Imported
    or hand-edited presets used to carry strings/lists/NaN straight
    into the sliders, crashing apply or the next save."""
    if not isinstance(values, dict):
        return {}
    clean = {}
    # Ranges match the GUI sliders: a hand-edited/imported preset
    # beyond them (smooth 30, thin 1000) used to snap silently in
    # the scale widget and then persist the snapped value on
    # close. Clamp here so the clamped value is what is shown,
    # applied, and saved, consistently. (CLI flags can still use
    # the wider fix() ranges; presets are GUI settings.)
    for key, lo, hi in (("raise", 0, 10), ("floor", -10, 5),
                        ("center_lift", -5, 5), ("despike", 0, 1)):
        v = values.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) \
                and math.isfinite(v):
            clean[key] = min(max(v, lo), hi)
    for key, lo, hi in (("smooth", 0, 4), ("thin", 1, 10),
                        ("loop_fade", 0, 90)):
        v = values.get(key)
        if isinstance(v, int) and not isinstance(v, bool):
            clean[key] = min(max(v, lo), hi)
    for key in ("dynamic", "remove_frozen", "mirror", "linear_interp",
                "smart_thin", "strip_single", "barefoot"):
        if isinstance(values.get(key), bool):
            clean[key] = values[key]
    v = values.get("speed")
    if isinstance(v, (int, float)) and not isinstance(v, bool) \
            and math.isfinite(v):
        clean["speed"] = min(max(v, 0.25), 2.0)
    v = values.get("stabilize")
    if isinstance(v, (int, float)) and not isinstance(v, bool) \
            and math.isfinite(v) and 0 <= v <= 1:
        clean["stabilize"] = v
    return clean


def _sanitize_config(cfg):
    """Coerce a loaded config to safe types. A hand-edited or corrupt
    settings file (presets as a list, width as a string, recent as a
    dict) used to crash startup or the menus."""
    out = json.loads(json.dumps(DEFAULTS))  # deep copy, no sharing
    if not isinstance(cfg, dict):
        return out
    for key, lo, hi in (("raise", 0, 10), ("floor", -10, 5),
                        ("center_lift", -5, 5)):
        v = cfg.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) \
                and math.isfinite(v):
            out[key] = min(max(v, lo), hi)
    if isinstance(cfg.get("guide"), bool):
        out["guide"] = cfg["guide"]
    if isinstance(cfg.get("easy_mode"), bool):
        out["easy_mode"] = cfg["easy_mode"]
    if isinstance(cfg.get("barefoot"), bool):
        out["barefoot"] = cfg["barefoot"]
    if isinstance(cfg.get("write_note"), bool):
        out["write_note"] = cfg["write_note"]
    if isinstance(cfg.get("geometry_saved"), bool):
        out["geometry_saved"] = cfg["geometry_saved"]
    for key in ("x", "y"):
        v = cfg.get(key)
        if isinstance(v, int) and not isinstance(v, bool) \
                and -10000 <= v <= 10000:
            out[key] = v
    for key, lo, hi in (("smooth", 0, 4), ("thin", 1, 10),
                        ("loop_fade", 0, 90)):
        v = cfg.get(key)
        if isinstance(v, int) and not isinstance(v, bool):
            out[key] = min(max(v, lo), hi)
    for key, lo, hi in (("speed", 0.25, 2.0), ("stabilize", 0, 1),
                        ("despike", 0, 1)):
        v = cfg.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) \
                and math.isfinite(v):
            out[key] = min(max(v, lo), hi)
    for key in ("mirror", "smart_thin", "linear_interp",
                "strip_single", "rename_model"):
        if isinstance(cfg.get(key), bool):
            out[key] = cfg[key]
    if cfg.get("auto_algorithm") in ("classic", "precise", "gentle"):
        out["auto_algorithm"] = cfg["auto_algorithm"]
    for key, lo, hi in (("width", 640, 5120), ("height", 480, 3200)):
        v = cfg.get(key)
        if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi:
            out[key] = v
    for key in ("last_dir", "last_model", "last_output_dir"):
        if isinstance(cfg.get(key), str):
            out[key] = cfg[key]
    if cfg.get("lang") in ("en", "ja"):
        out["lang"] = cfg["lang"]
    if cfg.get("theme") in ("light", "dark", "oled"):
        out["theme"] = cfg["theme"]
    elif cfg.get("dark_theme") is True:
        out["theme"] = "dark"
    out["dark_theme"] = out["theme"] != "light"
    for key in ("recent", "recent_models"):
        v = cfg.get(key)
        if isinstance(v, list):
            out[key] = [x for x in v if isinstance(x, str)][:8]
    dismissed = cfg.get("dismissed_popups")
    if isinstance(dismissed, dict):
        out["dismissed_popups"] = {
            str(k): True for k, v in dismissed.items() if v is True}
    presets = cfg.get("presets")
    if isinstance(presets, dict):
        out["presets"] = {
            str(name): _clean_preset(values)
            for name, values in presets.items()
            if str(name).strip() and str(name).strip() != "(none)"
            and isinstance(values, dict)}
    return out


def _migrate_legacy_config():
    """First run after a move/rename: copy the newest previous
    settings file (VMD Fixer folder, else ~/.fix-vmd.json) to the
    current settings path. Old files stay in place as backups.
    Returns True when the new file is ready to read."""
    if os.path.exists(CONFIG):
        return True
    source = None
    for candidate in LEGACY_CONFIGS:
        if os.path.abspath(CONFIG) != os.path.abspath(candidate) \
                and os.path.exists(candidate):
            source = candidate
            break
    if source is None:
        return False
    tmp = None
    try:
        folder = os.path.dirname(CONFIG)
        os.makedirs(folder, exist_ok=True)
        with open(source, "rb") as f:
            data = f.read()
        fd, tmp = tempfile.mkstemp(dir=folder, prefix=".settings.",
                                   suffix=".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, CONFIG)
        return True
    except Exception:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
        return False


def load_config():
    """Load settings, migrating legacy locations on first run.
    A corrupt current file falls back to an intact legacy backup
    instead of ignoring it and starting from defaults; the
    broken file is kept as .bak. A directory sitting at the
    settings path is never renamed away."""
    candidates = []
    if os.path.exists(CONFIG):
        candidates.append(CONFIG)
    elif _migrate_legacy_config():
        candidates.append(CONFIG)
    for candidate in LEGACY_CONFIGS:
        if os.path.abspath(candidate) != os.path.abspath(CONFIG) \
                and candidate not in candidates:
            candidates.append(candidate)
    for path in candidates:
        if os.path.isdir(path):
            continue  # never rename a directory away
        try:
            with open(path, encoding="utf-8") as f:
                loaded = json.load(f)
        except FileNotFoundError:
            continue
        except Exception:
            try:
                os.replace(path, path + ".bak")
            except OSError:
                pass
            continue
        if not isinstance(loaded, dict):
            try:
                os.replace(path, path + ".bak")
            except OSError:
                pass
            continue
        if os.path.abspath(path) != os.path.abspath(CONFIG) \
                and not os.path.isdir(CONFIG) \
                and not os.path.exists(CONFIG):
            # Heal the current location from the intact backup
            # (the corrupt file was just moved to .bak).
            try:
                folder = os.path.dirname(CONFIG)
                os.makedirs(folder, exist_ok=True)
                with open(path, "rb") as f:
                    data = f.read()
                fd, tmp = tempfile.mkstemp(
                    dir=folder, prefix=".settings.", suffix=".tmp")
                with os.fdopen(fd, "wb") as f:
                    f.write(data)
                os.replace(tmp, CONFIG)
            except Exception:
                pass
        return _sanitize_config(loaded)
    return _sanitize_config({})

def save_config(cfg):
    tmp = None
    try:
        target = os.path.realpath(CONFIG)
        folder = os.path.dirname(target) or "."
        os.makedirs(folder, exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            dir=folder, prefix=".settings.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        os.replace(tmp, target)
    except Exception:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass


PRESET_KEYS = ("raise", "floor", "center_lift", "smooth", "thin", "despike",
               "dynamic", "remove_frozen", "mirror", "speed",
               "stabilize", "loop_fade", "linear_interp",
               "smart_thin", "strip_single", "barefoot")


def save_preset(cfg, name, values):
    if not isinstance(cfg.get("presets"), dict):
        cfg["presets"] = {}
    cfg["presets"][name] = _clean_preset(values)
    save_config(cfg)


def rename_preset(cfg, old, new):
    presets = cfg.get("presets", {})
    if not isinstance(presets, dict):
        return False
    # never silently overwrite another preset by renaming onto it
    if old not in presets or not new or new == "(none)" or new in presets:
        return False
    presets[new] = presets.pop(old)
    save_config(cfg)
    return True


def delete_preset(cfg, name):
    if isinstance(cfg.get("presets"), dict):
        cfg["presets"].pop(name, None)
    save_config(cfg)


def _reject_duplicate_keys(pairs):
    """json object_pairs_hook: duplicate keys in an import file
    used to silently overwrite each other (json keeps the last)."""
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate key {key!r} in the file")
        obj[key] = value
    return obj


def _parse_preset_import(data):
    """Validate imported preset data. Returns (clean, None) or
    (None, error). A settings.json imported as presets used to
    create junk presets named "presets"/"dismissed_popups" from
    its nested dicts, and names that collide after stripping
    (" Mine " vs "Mine") silently overwrote each other."""
    if not isinstance(data, dict):
        return None, "that is not a preset file (expected a JSON object of preset names)"
    settings_keys = set(DEFAULTS)
    shared = set(data) & settings_keys
    if ("presets" in data and len(shared) >= 2) or len(shared) >= 3:
        return None, ("that looks like a Kinect VMD Polish settings "
                      "file, not a preset export; nothing was imported")
    clean = {}
    for raw_name, values in data.items():
        name = str(raw_name).strip()
        if not name or name == "(none)":
            continue
        if name in clean:
            return None, (f"duplicate preset name {name!r} in the "
                          "file; nothing was imported")
        if not isinstance(values, dict):
            return None, (f"preset {name!r} is not a settings "
                          "object; nothing was imported")
        clean[name] = _clean_preset(values)
    if not clean:
        return None, "no presets found in that file; nothing was imported"
    return clean, None


def merge_cuts(cuts):
    """Sort cut sections and merge ones that overlap or touch."""
    merged = []
    for a, b in sorted((min(a, b), max(a, b)) for a, b in cuts):
        if merged and a <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def settings_note_text(info):
    def clean(v):
        return str(v).replace("\n", " ").replace("\r", " ")
    lines = [f"Kinect VMD Polish {clean(info.get('version', ''))} settings",
             f"Saved: {clean(info.get('date', ''))}",
             f"Source: {clean(info.get('source', ''))}",
             f"Output: {clean(info.get('output', ''))}"]
    for key in ("start", "end", "raise", "floor", "center_lift",
                "smooth", "thin", "dynamic", "remove_frozen", "cuts",
                "mirror", "speed", "stabilize", "loop_fade",
                "linear_interp", "strip_single", "smart_thin", "despike",
                "barefoot", "barefoot_morph",
                "model", "ankle_y", "bone_frames"):
        if key in info:
            lines.append(f"{key}: {info[key]}".replace("\n", " ").replace("\r", " "))
    return "\n".join(lines) + "\n"


def read_settings_note(path):
    """Parse a settings note back into a dict of typed values."""
    info = {}
    for line in open(path, encoding="utf-8"):
        if ": " not in line:
            continue
        key, value = line.rstrip("\n").split(": ", 1)
        value = value.strip()
        if value in ("True", "False"):
            info[key] = value == "True"
            continue
        try:
            info[key] = int(value)
            continue
        except ValueError:
            pass
        try:
            info[key] = float(value)
            continue
        except ValueError:
            pass
        if value.startswith("["):
            try:
                import ast
                info[key] = ast.literal_eval(value)
                continue
            except Exception:
                pass
        info[key] = value
    return info


def write_settings_note(output_path, info):
    root, _ = os.path.splitext(output_path)
    # Numbered like outputs: an existing note is never silently
    # overwritten (it may be the only record of an older save).
    note = unique_path(root + "_settings.txt")
    with open(note, "w", encoding="utf-8") as f:
        f.write(settings_note_text(info))
    return note


def _clamp_position(x, y, width, height, screen_w, screen_h,
                    margin=8):
    """Clamp a window position so the whole window is on screen
    (or as much of it as fits, on a screen smaller than it)."""
    max_x = max(margin, screen_w - width - margin)
    max_y = max(margin, screen_h - height - margin)
    return (min(max(x, margin), max_x),
            min(max(y, margin), max_y))


def _initial_geometry(screen_w, screen_h, cfg):
    """(width, height, x, y) for the main window. A remembered
    geometry (geometry_saved) is reused, clamped on-screen so a
    window saved on a bigger/second monitor cannot open lost.
    Otherwise a sensible fraction of the screen, centered: the
    old fixed 920x900 default opened as a tall narrow slab on
    Ryan's Windows PC and overflowed shorter screens."""
    avail_w = max(screen_w - 16, 320)
    avail_h = max(screen_h - 48, 320)  # leave room for the taskbar
    if cfg.get("geometry_saved"):
        width = min(max(int(cfg.get("width") or 920), 640), avail_w)
        height = min(max(int(cfg.get("height") or 900), 480), avail_h)
        x = cfg.get("x")
        y = cfg.get("y")
        if not isinstance(x, int) or not isinstance(y, int):
            x = (screen_w - width) // 2
            y = max((avail_h - height) // 2, 8)
        x, y = _clamp_position(x, y, width, height,
                               screen_w, avail_h)
        return width, height, x, y
    width = min(1280, max(900, round(screen_w * 0.72)), avail_w)
    height = min(960, max(640, round(screen_h * 0.86)), avail_h)
    x = max((screen_w - width) // 2, 8)
    y = max((avail_h - height) // 2, 8)
    return width, height, x, y


def _dialog_position(parent_x, parent_y, parent_w, parent_h,
                     width, height, screen_w, screen_h):
    """Center a dialog on its parent, clamped on-screen. Tk
    Toplevels otherwise open at the screen's top-left corner,
    half-clipped (Ryan's Auto dialog)."""
    x = parent_x + (parent_w - width) // 2
    y = parent_y + (parent_h - height) // 2
    return _clamp_position(x, y, width, height, screen_w, screen_h)


# Widest the controls column (sliders, cuts, presets, header and
# Easy-mode buttons) is allowed to get. Maximized on Ryan's Windows
# PC the rows stretched the full screen: labels far left, sliders
# centered in a huge column, value boxes and Auto buttons far
# right, with hundreds of empty pixels between them. The graph
# still stretches full-width; only the controls cap and center.
MAX_CONTENT_WIDTH = 1060


def _content_width(available):
    """Width for the capped, centered controls column."""
    return max(0, min(int(available), MAX_CONTENT_WIDTH))


def _content_padx(available):
    """Side padding that caps a full-width frame's content at
    MAX_CONTENT_WIDTH and centers it (8px on narrow windows)."""
    available = int(available)
    if available <= MAX_CONTENT_WIDTH + 16:
        return 8
    return (available - MAX_CONTENT_WIDTH) // 2


AUTO_ALGORITHMS = ("classic", "precise", "gentle")


def auto_raise_value(series, start, end, algorithm="precise",
                     ik_frames=None):
    """Foot-lift suggestion. Classic: median of all IK heights,
    rounded to 0.1 (the pre-1.70 heuristic, kept selectable).
    Precise: median of planted frames only (low + slow), two
    decimals — swing frames no longer pull the median up
    (justwokr: classic 4.6, planted median 4.74). Gentle:
    classic, capped so it never over-lifts."""
    if algorithm == "precise" and ik_frames:
        vals = []
        kept = list(range(start, end + 1))
        for name in ("左足ＩＫ", "右足ＩＫ"):
            frames = ik_frames.get(name, {})
            planted = _planted_frames(frames, kept, 0.0, 1.0)
            vals += [frames[f][1] for f in kept
                     if planted.get(f) and f in frames
                     and math.isfinite(frames[f][1])]
        if vals:
            vals.sort()
            median = vals[len(vals) // 2]
            return round(min(max(-median, 0), 10), 2)
    vals = []
    for name in ("左足ＩＫ", "右足ＩＫ"):
        vals += [y for f, y in series.get(name, {}).items()
                 if start <= f <= end and math.isfinite(y)]
    if not vals:
        return None
    vals.sort()
    median = vals[len(vals) // 2]
    value = round(min(max(-median, 0), 10), 1)
    if algorithm == "gentle":
        value = round(min(value, 2.0), 1)
    return value


def auto_thin_value(series, start, end, algorithm="precise",
                    density=None):
    """Thinning suggestion. Classic/gentle: keyframe density
    only. Precise: largest thin (cap 3) whose dropped-frame
    interpolation error (center + feet, 95th percentile) stays
    under 0.06 units — density alone thinned justwokr to 3
    while its p95 error at thin 2 was already 0.063."""
    if algorithm != "precise":
        if density is None:
            return None
        if density > 8:
            return 2 if algorithm == "gentle" else 3
        if density > 4:
            return 2
        return 1
    best = 1
    for thin in (2, 3):
        emitted = [f for i, f in enumerate(range(start, end + 1))
                   if i % thin == 0 or f == end]
        errs = []
        for name in ("センター", "左足ＩＫ", "右足ＩＫ"):
            vals = series.get(name, {})
            for a, b in zip(emitted, emitted[1:]):
                if a not in vals or b not in vals:
                    continue
                for f in range(a + 1, b):
                    if f in vals and math.isfinite(vals[f]):
                        errs.append(abs(vals[f] - (
                            vals[a] + (vals[b] - vals[a])
                            * (f - a) / (b - a))))
        if not errs:
            return 1
        errs.sort()
        if errs[int(len(errs) * 0.95)] <= 0.06:
            best = thin
    return best


def auto_smooth_value(jitter, algorithm="precise"):
    """Smoothing suggestion from measured jitter. Precise adds
    a 4th step for very noisy captures (sexy__i_think jitter
    0.019) and steps up one earlier at each level, because
    unsmoothed Kinect jitter reads as leg twitch in the render
    (Ryan, 2026-12-28); gentle never goes past 1, classic keeps
    the original thresholds."""
    if algorithm == "gentle":
        return 1 if jitter > 0.008 else 0
    if algorithm == "precise":
        if jitter > 0.016:
            return 4
        if jitter > 0.008:
            return 3
        if jitter > 0.003:
            return 2
        return 0
    if jitter > 0.016:
        return 3
    if jitter > 0.008:
        return 2
    if jitter > 0.003:
        return 1
    return 0


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.title(f"Kinect VMD Polish v{VERSION}")
        try:
            self._icon = tk.PhotoImage(data=ICON_PNG_B64)
            self.iconphoto(True, self._icon)
        except Exception:
            pass
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        width, height, win_x, win_y = _initial_geometry(
            screen_w, screen_h, self.cfg)
        self.geometry(f"{width}x{height}+{win_x}+{win_y}")
        self.minsize(min(900, max(screen_w - 16, 320)),
                     min(640, max(screen_h - 48, 320)))
        self._geometry_job = None
        self._geometry_baseline = None
        self._geometry_user_changed = False
        self.bind("<Configure>", self._geometry_changed)
        self.src = tk.StringVar()
        self.series = None
        self.center_pos = {}
        self.last = 976
        self.start = tk.IntVar(value=0)
        self.end = tk.IntVar(value=976)
        self.raise_by = tk.DoubleVar(value=self.cfg['raise'])
        self.floor = tk.DoubleVar(value=self.cfg['floor'])
        self.guide = tk.BooleanVar(value=self.cfg['guide'])
        self.theme = tk.StringVar(value=self.cfg.get('theme', 'dark' if self.cfg.get('dark_theme') else 'light'))
        self.easy_mode = tk.BooleanVar(value=self.cfg.get('easy_mode', False))
        self.barefoot = tk.BooleanVar(value=self.cfg.get('barefoot', False))
        self.remove_frozen = tk.BooleanVar(value=False)
        self.cuts = []  # list of (first,last) frame sections to cut out
        self.cuts_undo = []  # snapshots of self.cuts, for Ctrl+Z
        self.cuts_redo = []
        self.ankle_y = None
        self.foot = None
        self.dynamic = tk.BooleanVar(value=False)
        self.smooth = tk.IntVar(value=self.cfg['smooth'])
        self.thin = tk.IntVar(value=self.cfg.get('thin', 1))
        self.center_lift = tk.DoubleVar(value=self.cfg.get('center_lift', 0.0))
        self.view = None  # (first,last) frame window, None = whole file
        self.auto_end_mark = None  # cached Auto end suggestion, drawn as a marker
        self.hover_frame = None
        self._adj_cache = (None, ({}, {}))
        self._sole_ctx_cache = (None, None)
        self._src_cache = (None, None)
        self._draw_job = None
        self._drag = None
        for v in (self.start, self.end, self.raise_by, self.floor, self.guide, self.remove_frozen, self.dynamic, self.smooth, self.thin, self.center_lift):
            v.trace_add("write", lambda *_: self.draw())

        # Header buttons/labels live in their own frame so the
        # whole block can cap at MAX_CONTENT_WIDTH and center on
        # wide/maximized windows (see _layout_content); the graph
        # below still stretches the full window width.
        self.header = tk.Frame(self)
        self.header.grid(row=0, column=0, columnspan=4, rowspan=2,
                         sticky="ew", padx=8)
        for col in range(4):
            self.header.columnconfigure(col, weight=1, uniform="header")
        tk.Button(self.header, text="Open motion (.vmd)…", command=self.open_file).grid(
            row=0, column=0, columnspan=2, sticky="ew", padx=8, pady=8)
        tk.Button(self.header, text="Open model (.pmx)…",
                  command=self.open_model).grid(row=0, column=2, columnspan=2, sticky="ew", padx=8, pady=8)
        self.src_label = tk.Label(self.header, text="", anchor="w")
        self.src_label.grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=8)
        self.src.trace_add("write", lambda *_: self._update_src_label())
        header_toggles = tk.Frame(self.header)
        header_toggles.grid(row=1, column=2, sticky="e", padx=8)
        self.easy_toggle = tk.Checkbutton(
            header_toggles, text="Easy mode", variable=self.easy_mode,
            command=self.toggle_easy_mode)
        self.easy_toggle.pack(side="left")
        self.barefoot_toggle = tk.Checkbutton(
            header_toggles, text="Barefoot", variable=self.barefoot,
            command=self.toggle_barefoot)
        self.barefoot_toggle.pack(side="left")
        self.model_label = tk.Label(
            self.header, text="No model loaded", anchor="e",
            justify="right", fg="#666", wraplength=240)
        self.model_label.grid(row=1, column=3, sticky="ew", padx=8)
        self.barefoot_hint = tk.Label(
            self.header, text="", anchor="w", justify="left",
            fg="#b35c00", wraplength=760)
        self.header.bind("<Configure>", self._layout_header)
        self.barefoot_hint.grid(row=2, column=0, columnspan=4,
                                sticky="ew", padx=8)
        self.barefoot_hint.grid_remove()
        self.canvas = tk.Canvas(self, width=560, height=260, bg="#101820")
        self.canvas.grid(row=2, column=0, columnspan=4, padx=8, pady=8, sticky="nsew")
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<MouseWheel>", self.zoom)
        self.canvas.bind("<Button-4>", self.zoom)
        self.canvas.bind("<Button-5>", self.zoom)
        self.canvas.bind("<ButtonPress-1>", lambda e: setattr(self, "_drag", e.x))
        self.canvas.bind("<B1-Motion>", self.pan)
        self.canvas.bind("<Double-Button-1>", lambda e: (setattr(self, "view", None), self.draw()))
        self.canvas.bind("<Motion>", self.hover)
        self.canvas.bind("<Leave>", lambda e: (
            setattr(self, "hover_frame", None), self.draw()))
        self.canvas.bind("<Control-Button-1>", self.graph_cut_click)
        # Controls live in a scrollable area so the window fits
        # smaller screens (1366x768 laptops included); the graph and
        # verdict stay visible while the sliders scroll.
        self._scroll = tk.Canvas(self, highlightthickness=0)
        self._scroll.grid(row=3, column=0, columnspan=3, sticky="nsew")
        self.rowconfigure(3, weight=2)
        self._scrollbar = tk.Scrollbar(self, orient="vertical",
                                       command=self._scroll.yview)
        self._scrollbar.grid(row=3, column=3, sticky="ns")
        self._scroll.configure(yscrollcommand=self._scrollbar.set)
        self.controls = tk.Frame(self._scroll)
        self.controls.columnconfigure(1, weight=1)
        self._scroll_window = self._scroll.create_window(
            (0, 0), window=self.controls, anchor="nw")
        self.controls.bind("<Configure>",
                           lambda e: self._update_scrollregion())
        self._scroll.bind("<Configure>", self._layout_controls)
        def scroll_controls(e):
            if e.widget is self.canvas:
                return
            try:
                if e.widget.winfo_toplevel() is not self:
                    return  # modal dialog open; don't scroll behind it
            except Exception:
                pass
            delta = -1 if getattr(e, "delta", 0) > 0 else 1
            if getattr(e, "num", None) == 4:
                delta = -1
            elif getattr(e, "num", None) == 5:
                delta = 1
            self._scroll.yview_scroll(delta, "units")
        self.bind_all("<MouseWheel>", scroll_controls)
        self.bind_all("<Button-4>", scroll_controls)
        self.bind_all("<Button-5>", scroll_controls)
        self.start_scale = self.slider("Start frame", self.start, 0, 976, 3)
        self.end_scale = self.slider("End frame", self.end, 0, 976, 4, auto=self.auto_end_btn)
        self.slider("Foot lift", self.raise_by, 0, 10, 5, 0.01, auto=self.auto_raise_btn)
        self.slider("Floor level", self.floor, -10, 5, 6, 0.01, auto=self.auto_floor_btn)
        self.slider("Smoothing (0 = off)", self.smooth, 0, 4, 7)
        self.slider("Keep every Nth frame (1 = all)", self.thin, 1, 10, 8)
        self.slider("Center lift", self.center_lift, -5, 5, 9, 0.01, auto=self.auto_center_btn)
        self.speed = tk.DoubleVar(value=self.cfg.get("speed", 1.0))
        self.speed.trace_add("write", lambda *_: self.draw())
        self.slider("Speed (1 = original)", self.speed, 0.25, 2.0, 10, 0.01)
        self.stabilize = tk.DoubleVar(
            value=self.cfg.get("stabilize", 0.0))
        self.stabilize.trace_add("write", lambda *_: self.draw())
        self.slider("Center stabilize (0 = off)", self.stabilize, 0, 1, 11, 0.01)
        self.loop_fade = tk.IntVar(value=self.cfg.get("loop_fade", 0))
        self.loop_fade.trace_add("write", lambda *_: self.draw())
        self.slider("Loop fade frames (0 = off)", self.loop_fade, 0, 90, 12)
        self.verdict = tk.Label(self.controls, text="Open a motion file to begin.",
                                font=("TkDefaultFont", 11, "bold"),
                                wraplength=760, justify="left")
        tk.Checkbutton(self.controls, text="Remove frozen sections",
                       variable=self.remove_frozen).grid(row=13, column=0, columnspan=2, sticky="w", padx=8)
        self.mirror = tk.BooleanVar(value=self.cfg.get("mirror", False))
        self.linear_interp = tk.BooleanVar(
            value=self.cfg.get("linear_interp", False))
        self.strip_single = tk.BooleanVar(
            value=self.cfg.get("strip_single", False))
        self.rename_model = tk.BooleanVar(
            value=self.cfg.get("rename_model", False))
        self.smart_thin = tk.BooleanVar(
            value=self.cfg.get("smart_thin", False))
        self.smart_thin.trace_add("write", lambda *_: self.draw())
        self.contact_marks = tk.BooleanVar(value=True)
        self.contact_marks.trace_add("write", lambda *_: self.draw())
        # Beside Auto (all), not in column 3 alone: its long label
        # used to force column 3 wide, which pushed every slider
        # row's Auto button far right of its value box.
        tk.Checkbutton(self.controls, text="Strip single-keyframe bones", variable=self.strip_single).grid(
            row=16, column=2, columnspan=2, sticky="w", padx=8)
        tk.Checkbutton(self.controls, text="Linear interpolation", variable=self.linear_interp).grid(
            row=14, column=2, columnspan=2, sticky="w", padx=8)
        tk.Checkbutton(self.controls, text="Mirror left-right", variable=self.mirror).grid(
            row=13, column=2, columnspan=2, sticky="w", padx=8)
        tk.Checkbutton(self.controls, text="Dynamic foot-lock (needs model; overrides positive floor level)",
                       variable=self.dynamic, command=self.dynamic_toggled).grid(row=14, column=0, columnspan=2, sticky="w", padx=8)
        self.verdict.grid(row=15, column=0, columnspan=3, pady=4)
        tk.Button(self.controls, text="Auto (all)", command=self.auto_all).grid(
            row=16, column=1, padx=8, pady=2)
        self.auto_algorithm = tk.StringVar(
            value=self.cfg.get("auto_algorithm", "precise"))
        self.write_note = tk.BooleanVar(value=self.cfg.get("write_note", True))
        self.write_note.trace_add("write", lambda *_: self._persist_write_note())
        cutrow = tk.Frame(self.controls)
        cutrow.grid(row=17, column=0, columnspan=3, sticky="ew", padx=8, pady=4)
        tk.Label(cutrow, text="Cut section: frames").pack(side="left")
        self.cut_a = tk.Entry(cutrow, width=7); self.cut_a.pack(side="left", padx=4)
        tk.Label(cutrow, text="to").pack(side="left")
        self.cut_b = tk.Entry(cutrow, width=7); self.cut_b.pack(side="left", padx=4)
        for entry in (self.cut_a, self.cut_b):
            def cut_nudge(delta, entry=entry):
                def handler(e):
                    try:
                        v = int(entry.get() or 0)
                    except ValueError:
                        v = 0
                    v += delta * (10 if e.state & 0x0001 else 1)
                    entry.delete(0, "end"); entry.insert(0, str(max(v, 0)))
                    return "break"
                return handler
            entry.bind("<Left>", cut_nudge(-1)); entry.bind("<Down>", cut_nudge(-1))
            entry.bind("<Right>", cut_nudge(1)); entry.bind("<Up>", cut_nudge(1))
        tk.Button(cutrow, text="Add cut", command=self.add_cut).pack(side="left", padx=4)
        tk.Button(cutrow, text="Remove selected", command=self.remove_cut).pack(side="left", padx=4)
        tk.Button(cutrow, text="Undo", command=self.undo_cuts).pack(side="left", padx=4)
        self.cut_total = tk.Label(self.controls, text="")
        self.cut_total.grid(row=17, column=3, sticky="w", padx=8)
        def shortcut(fn, skip_entry=False, advanced=False):
            def handler(e):
                try:
                    if e.widget.winfo_toplevel() is not self:
                        return
                except Exception:
                    pass
                if skip_entry and isinstance(e.widget, tk.Entry):
                    return
                # Advanced shortcuts stay dead in Easy mode: the
                # controls they drive are hidden there.
                if advanced and self.easy_mode.get():
                    return
                fn()
            return handler
        self.bind_all("<Control-z>", shortcut(self.undo_cuts, True, True))
        self.bind_all("<Control-Z>", shortcut(self.redo_cuts, True, True))
        self.bind_all("<Control-y>", shortcut(self.redo_cuts, True, True))
        self.bind_all("<Control-Y>", shortcut(self.redo_cuts, True, True))
        self.bind_all("<Control-o>", shortcut(self.open_file))
        self.bind_all("<Control-s>", shortcut(self.save))
        self.bind_all("<Control-b>", shortcut(self.batch, advanced=True))
        self.cut_list = tk.Listbox(self.controls, height=3)
        self.cut_list.grid(row=18, column=0, columnspan=3, sticky="ew", padx=8)
        self.cut_list.bind("<Double-Button-1>", self.zoom_to_cut)
        preset_row = self.preset_row = tk.Frame(self.controls)
        preset_row.grid(row=19, column=0, columnspan=4, sticky="ew", padx=8, pady=2)
        tk.Label(preset_row, text="Preset:").pack(side="left")
        self.preset_var = tk.StringVar(value="(none)")
        self.preset_menu = tk.OptionMenu(preset_row, self.preset_var, "(none)",
                                         command=self.apply_preset)
        self.preset_menu.pack(side="left", padx=4)
        tk.Button(preset_row, text="Save preset…", command=self.save_preset_btn).pack(side="left", padx=4)
        tk.Button(preset_row, text="Delete preset", command=self.delete_preset_btn).pack(side="left", padx=4)
        self.refresh_presets()
        # Equal halves: spanning grid columns 0-1 vs 2-3 made
        # Save several times wider than Batch on wide windows
        save_row = tk.Frame(self.controls)
        save_row.grid(row=20, column=0, columnspan=4, sticky="ew",
                      padx=8, pady=8)
        save_row.columnconfigure(0, weight=1, uniform="save")
        save_row.columnconfigure(1, weight=1, uniform="save")
        tk.Button(save_row, text="Save cleaned motion…", command=self.save).grid(
            row=0, column=0, sticky="ew", padx=(0, 4))
        tk.Button(save_row, text="Batch clean…", command=self.batch).grid(
            row=0, column=1, sticky="ew", padx=(4, 0))
        self.status = tk.Label(self.controls, text="", anchor="w", fg="#555")
        self.status.grid(row=21, column=0, columnspan=4, sticky="ew", padx=8, pady=2)
        # Easy mode: the three beginner steps only. The advanced
        # controls frame (sliders, cuts, presets) and the menu bar
        # are hidden, not reset, so toggling back restores the exact
        # same settings. The choice persists in the settings file.
        self.easy_frame = tk.Frame(self)
        self.easy_frame.grid(row=3, column=0, columnspan=4,
                             sticky="nsew", padx=8, pady=8)
        self.easy_frame.columnconfigure(0, weight=1)
        tk.Label(self.easy_frame,
                 text="1. Open a motion.  2. Run Auto (all) and check the values.  3. Save the cleaned motion.",
                 font=("TkDefaultFont", 11, "bold"), wraplength=760,
                 justify="left").grid(row=0, column=0, sticky="w", pady=4)
        tk.Label(self.easy_frame,
                 text="Advanced sliders, cuts, presets, and menus are hidden in Easy mode. Your settings are not changed.",
                 fg="#555", wraplength=760, justify="left").grid(
                     row=1, column=0, sticky="w", pady=2)
        easy_buttons = tk.Frame(self.easy_frame)
        easy_buttons.grid(row=2, column=0, sticky="ew", pady=8)
        for col in range(4):
            easy_buttons.columnconfigure(col, weight=1, uniform="easy")
        tk.Button(easy_buttons, text="Open motion (.vmd)…",
                  command=self.open_file).grid(row=0, column=0, sticky="ew", padx=4)
        tk.Button(easy_buttons, text="Auto (all)",
                  command=self.auto_all).grid(row=0, column=1, sticky="ew", padx=4)
        tk.Button(easy_buttons, text="Save cleaned motion…",
                  command=self.save).grid(row=0, column=2, sticky="ew", padx=4)
        tk.Button(easy_buttons, text="Show advanced controls",
                  command=self.exit_easy_mode).grid(row=0, column=3, sticky="ew", padx=4)
        self.easy_verdict = tk.Label(
            self.easy_frame, text="Open a motion file to begin.",
            font=("TkDefaultFont", 11, "bold"), anchor="w",
            wraplength=760, justify="left")
        self.easy_verdict.grid(row=3, column=0, sticky="ew", pady=4)
        self.easy_status = tk.Label(self.easy_frame, text="", anchor="w", fg="#555")
        self.easy_status.grid(row=4, column=0, sticky="ew", pady=2)
        self.easy_frame.grid_remove()
        # Pinned bar: verdict + Auto + Save always visible, not
        # below the scroll fold at normal window sizes
        self.pinned = tk.Frame(self)
        self.pinned.grid(row=4, column=0, columnspan=4,
                         sticky="ew", padx=8, pady=(0, 8))
        self.pinned.columnconfigure(0, weight=1)
        self.pinned_verdict = tk.Label(
            self.pinned, text="Open a motion file to begin.",
            font=("TkDefaultFont", 11, "bold"), anchor="w",
            justify="left", wraplength=760)
        self.pinned_verdict.grid(row=0, column=0, sticky="ew")
        tk.Label(self.pinned, text="Auto:").grid(row=0, column=1)
        tk.OptionMenu(self.pinned, self.auto_algorithm,
                      *AUTO_ALGORITHMS,
                      command=self._set_auto_algorithm).grid(
                          row=0, column=2, padx=2)
        tk.Button(self.pinned, text="Auto (all)",
                  command=self.auto_all).grid(
                      row=0, column=3, padx=4)
        tk.Button(self.pinned, text="Save cleaned motion…",
                  command=self.save).grid(row=0, column=4, padx=4)
        self.despike = tk.DoubleVar(value=self.cfg.get("despike", 0.0))
        self.despike.trace_add("write", lambda *_: self.draw())
        self.slider("Spike repair (0 = off)", self.despike, 0, 1, 22, 0.01)
        def scroll_to_focused(e):
            try:
                y = e.widget.winfo_rooty() - self.controls.winfo_rooty()
                total = max(self.controls.winfo_reqheight(), 1)
                view_h = self._scroll.winfo_height()
                top = self._scroll.yview()[0] * total
                if y < top or y + e.widget.winfo_height() > top + view_h:
                    self._scroll.yview_moveto(max(y - 20, 0) / total)
            except Exception:
                pass
        def bind_focus(widget):
            widget.bind("<FocusIn>", scroll_to_focused, add="+")
            for child in widget.winfo_children():
                bind_focus(child)
        bind_focus(self.controls)
        self.build_menus()
        self.apply_easy_mode()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        last_model = self.cfg.get("last_model", "")
        if last_model and os.path.exists(last_model):
            try:
                self.foot = read_pmx_foot(
                    last_model, barefoot=bool(self.barefoot.get()))
                self.ankle_y = self.foot["ankle_y"] if self.foot else None
            except Exception:
                self.foot = None
                self.ankle_y = None
            if self.ankle_y is not None:
                self.model_label.config(text=self._model_label_text(
                    last_model))
        if self.cfg.get("lang") == "ja":
            self.apply_language()
        self._update_barefoot_hint()
        self.draw()
        if self.theme.get() != 'light':
            self.apply_theme()
        self.after(400, self._capture_geometry_baseline)
        # Quiet update check shortly after launch; only speaks
        # up when a newer release exists (Help > Check for
        # updates is the manual path).
        self._enable_drag_drop()
        self.after(2000, lambda: self.check_for_updates(quiet=True))

    def _model_label_text(self, path):
        name = os.path.basename(path)
        note = self.foot.get("barefoot_note") if self.foot else ""
        # The label column is narrow: shorten the filename, never
        # the barefoot note (it wraps; see _layout_header).
        limit = 26 if note else 42
        if len(name) > limit:
            name = name[:limit - 1] + "…"
        text = f"{name} (ankle {self.ankle_y:.2f})"
        if note:
            text += f" — {note}"
        return text

    def _update_src_label(self):
        # full paths squeezed the header toggles off-screen;
        # show the filename, keep the full path in self.src
        path = self.src.get()
        self.src_label.config(
            text=os.path.basename(path) if path else "")

    def _layout_header(self, event=None):
        """Wrap the barefoot hint to the header's actual width
        (a fixed 1000px wraplength clipped at the 900px minimum
        window) and the model label to its column width."""
        try:
            width = self.header.winfo_width()
            if width <= 1:
                return
            self.barefoot_hint.config(
                wraplength=max(width - 16, 200))
            self.model_label.config(
                wraplength=max(width // 4 - 16, 120))
        except Exception:
            pass

    def _update_barefoot_hint(self):
        """Show Ryan's barefoot rule whenever Barefoot is on:
        only for models without their own MMD height correction,
        naming the counted morphs when detection found them."""
        if not hasattr(self, "barefoot_hint"):
            return
        if self.barefoot.get():
            self.barefoot_hint.config(text=barefoot_guidance(
                self.foot, self.cfg.get("lang", "en")))
            self.barefoot_hint.grid()
            self._layout_header()
        else:
            self.barefoot_hint.grid_remove()

    def _show_barefoot_prompt(self):
        """Barefoot guidance popup on enable, with a persisted
        "Don't show again" (Settings > Reset popup preferences
        re-enables it). Returns True when shown."""
        if self.cfg.get("dismissed_popups", {}).get(
                "barefoot_guidance"):
            return False
        win = tk.Toplevel(self)
        self._barefoot_prompt_win = win
        win.title(self._t("Barefoot"))
        win.resizable(False, False)
        tk.Label(win, text=barefoot_guidance(
            self.foot, self.cfg.get("lang", "en")),
            justify="left", wraplength=460).grid(
            row=0, column=0, padx=12, pady=12, sticky="w")
        dont = tk.BooleanVar(value=False)
        self._barefoot_dont_show = dont
        tk.Checkbutton(win, text=self._t("Don't show again"),
                       variable=dont).grid(
            row=1, column=0, padx=12, sticky="w")
        def ok():
            if dont.get():
                dismissed = dict(
                    self.cfg.get("dismissed_popups", {}))
                dismissed["barefoot_guidance"] = True
                self.cfg["dismissed_popups"] = dismissed
                save_config(self.cfg)
            win.destroy()
        self._barefoot_prompt_ok = tk.Button(
            win, text="OK", command=ok, width=10)
        self._barefoot_prompt_ok.grid(row=2, column=0, pady=10)
        win.protocol("WM_DELETE_WINDOW", ok)
        win.bind("<Escape>", lambda e: ok())
        win.bind("<Return>", lambda e: ok())
        win.bind("<KP_Enter>", lambda e: ok())
        self._center_dialog(win)
        win.grab_set()
        self._barefoot_prompt_ok.focus_set()
        return True

    def reset_popup_preferences(self, parent=None):
        """Re-enable every dismissed popup (Settings button)."""
        self.cfg["dismissed_popups"] = {}
        save_config(self.cfg)
        messagebox.showinfo(
            self._t("Settings"),
            self._t("Dismissed popups will show again."),
            parent=parent or self)

    def toggle_barefoot(self):
        """Persist immediately (like Easy mode), then defer the
        model re-measure + redraw one event-loop tick so the
        checkbox tick paints instantly instead of after the
        ~1s re-measure/verdict rebuild (Ryan, 2026-12-28)."""
        self.cfg["barefoot"] = bool(self.barefoot.get())
        save_config(self.cfg)
        self._barefoot_gen = getattr(self, "_barefoot_gen", 0) + 1
        gen = self._barefoot_gen
        self.after(10, lambda: self._apply_barefoot(gen))

    def _apply_barefoot(self, gen=None):
        """Re-measure the loaded model's sole with the barefoot
        morph applied, so foot-lock/Auto use bare-foot geometry
        right away."""
        # A rapid double-toggle queues two applies; only the
        # latest one re-measures.
        if gen is not None and gen != getattr(
                self, "_barefoot_gen", gen):
            return
        path = self.cfg.get("last_model", "")
        if self.ankle_y is not None and path and os.path.exists(path):
            try:
                foot = read_pmx_foot(
                    path, barefoot=bool(self.barefoot.get()))
            except Exception:
                foot = None
            if foot is not None:
                self.foot = foot
                self.ankle_y = foot["ankle_y"]
                self.model_label.config(
                    text=self._model_label_text(path))
            else:
                messagebox.showwarning(
                    "Kinect VMD Polish",
                    "Could not re-measure the model for Barefoot "
                    "mode; the previous sole geometry is still "
                    "in use.")
        self._update_barefoot_hint()
        self.draw(immediate=True)
        if self.barefoot.get():
            self._show_barefoot_prompt()

    def toggle_easy_mode(self):
        """Persist the Easy mode choice immediately, so it survives
        even if the window is killed instead of closed cleanly."""
        self.cfg["easy_mode"] = bool(self.easy_mode.get())
        save_config(self.cfg)
        self.apply_easy_mode()

    def exit_easy_mode(self):
        self.easy_mode.set(False)
        self.toggle_easy_mode()

    def apply_easy_mode(self):
        if not hasattr(self, "easy_frame"):
            return
        if self.easy_mode.get():
            self._scroll.grid_remove()
            self._scrollbar.grid_remove()
            if hasattr(self, "pinned"):
                self.pinned.grid_remove()
            self.easy_frame.grid()
            # Padding may be stale from before it was hidden
            self._content_padx_applied = None
            self._layout_content()
            # Hide advanced menus too; the Easy mode checkbox at the
            # top (and Show advanced controls) remain as the way back.
            self.config(menu=tk.Menu(self))
        else:
            self.easy_frame.grid_remove()
            self._scroll.grid()
            self._scrollbar.grid()
            if hasattr(self, "pinned"):
                self.pinned.grid()
            self.build_menus()
        self.draw()

    def refresh_recent(self):
        if hasattr(self, "menubar"):
            self.build_menus()

    def build_menus(self):
        """Menu bar: File / Edit / Presets / Tools / Options / Help.
        Secondary actions live here instead of crowding the preset row;
        the main window keeps Open, Auto, Save, and Batch visible."""
        if getattr(self, "easy_mode", None) is not None and self.easy_mode.get():
            self.config(menu=tk.Menu(self))
            return
        ja = self.cfg.get("lang") == "ja"
        def L(en, jp):
            return jp if ja else en
        bar = tk.Menu(self)
        file_menu = tk.Menu(bar, tearoff=0)
        file_menu.add_command(label=L("Open motion (.vmd)…", "モーションを開く (.vmd)…"),
                              accelerator="Ctrl+O", command=self.open_file)
        file_menu.add_command(label=L("Open model (.pmx)…", "モデルを開く (.pmx)…"),
                              command=self.open_model)
        recent_menu = tk.Menu(file_menu, tearoff=0)
        recent = [p for p in self.cfg.get("recent", []) if os.path.exists(p)]
        if not recent:
            recent_menu.add_command(label="(none)", state="disabled")
        for path in recent:
            recent_menu.add_command(label=os.path.basename(path),
                                    command=lambda p=path: self.load_path(p))
        file_menu.add_cascade(label=L("Recent motions", "最近のモーション"), menu=recent_menu)
        model_menu = tk.Menu(file_menu, tearoff=0)
        models = [p for p in self.cfg.get("recent_models", [])
                  if os.path.exists(p)]
        if not models:
            model_menu.add_command(label="(none)", state="disabled")
        for path in models:
            model_menu.add_command(
                label=os.path.basename(path),
                command=lambda p=path: self.load_model_path(p))
        file_menu.add_cascade(label=L("Recent models", "最近のモデル"), menu=model_menu)
        file_menu.add_separator()
        file_menu.add_command(label=L("Save cleaned motion…", "修正モーションを保存…"),
                              accelerator="Ctrl+S", command=self.save)
        file_menu.add_command(label=L("Batch clean…", "一括修正…"),
                              accelerator="Ctrl+B", command=self.batch)
        file_menu.add_command(
            label=L("Batch clean folder…", "フォルダ一括修正…"),
            command=self.batch_folder)
        file_menu.add_command(label=L("Append motion…", "モーションを追加…"),
                              command=self.append_btn)
        file_menu.add_command(label=L("Load settings note…", "設定メモを読み込む…"),
                              command=self.load_note)
        file_menu.add_separator()
        file_menu.add_command(label=L("Settings…", "設定…"), command=self.settings)
        file_menu.add_command(label=L("Exit", "終了"), command=self.on_close)
        bar.add_cascade(label=L("File", "ファイル"), menu=file_menu)

        edit_menu = tk.Menu(bar, tearoff=0)
        edit_menu.add_command(label=L("Undo cut", "カットを元に戻す"),
                              accelerator="Ctrl+Z", command=self.undo_cuts)
        edit_menu.add_command(label=L("Redo cut", "カットをやり直す"),
                              accelerator="Ctrl+Y", command=self.redo_cuts)
        edit_menu.add_command(label=L("Reset settings", "設定をリセット"),
                              command=self.reset_settings)
        bar.add_cascade(label=L("Edit", "編集"), menu=edit_menu)

        preset_menu = tk.Menu(bar, tearoff=0)
        apply_menu = tk.Menu(preset_menu, tearoff=0)
        for name in ["(none)"] + sorted(self.cfg.get("presets", {})):
            apply_menu.add_command(label=name,
                                   command=lambda n=name: self.apply_preset(n))
        preset_menu.add_cascade(label=L("Apply preset", "プリセットを適用"), menu=apply_menu)
        preset_menu.add_command(label=L("Save preset…", "プリセット保存…"),
                                command=self.save_preset_btn)
        preset_menu.add_command(label=L("Delete preset", "プリセット削除"),
                                command=self.delete_preset_btn)
        preset_menu.add_command(label=L("Rename preset…", "プリセット名を変更…"),
                                command=self.rename_preset_btn)
        preset_menu.add_command(label=L("Duplicate preset…", "プリセットを複製…"),
                                command=self.duplicate_preset_btn)
        preset_menu.add_separator()
        preset_menu.add_command(label=L("Export presets…", "プリセットを書き出す…"),
                                command=self.export_presets)
        preset_menu.add_command(label=L("Import presets…", "プリセットを読み込む…"),
                                command=self.import_presets)
        bar.add_cascade(label=L("Presets", "プリセット"), menu=preset_menu)

        tools_menu = tk.Menu(bar, tearoff=0)
        tools_menu.add_command(label=L("Auto (all)", "自動 (全て)"), command=self.auto_all)
        tools_menu.add_command(label=L("Motion stats…", "モーション情報…"), command=self.stats)
        tools_menu.add_command(label=L("Save graph image (.ps)…", "グラフ画像を保存 (.ps)…"),
                               command=self.save_graph)
        tools_menu.add_separator()
        tools_menu.add_command(label=L("Language: English", "言語: 日本語"),
                               command=self.toggle_language)
        bar.add_cascade(label=L("Tools", "ツール"), menu=tools_menu)

        options_menu = tk.Menu(bar, tearoff=0)
        options_menu.add_checkbutton(label=L("Easy mode", "簡単モード"),
                                     variable=self.easy_mode,
                                     command=self.toggle_easy_mode)
        options_menu.add_checkbutton(label=L("Show guide", "ガイドを表示"),
                                     variable=self.guide)
        options_menu.add_checkbutton(label=L("Write settings note", "設定メモを保存"),
                                     variable=self.write_note)
        options_menu.add_checkbutton(label=L("Rename motion to model", "モーション名をモデル名に"),
                                     variable=self.rename_model)
        options_menu.add_checkbutton(label=L("Smart thinning (keep peaks)", "スマート間引き"),
                                     variable=self.smart_thin)
        options_menu.add_checkbutton(label=L("Foot contact markers", "足の接地マーカー"),
                                     variable=self.contact_marks)
        for value, label in (("light", L("Theme: Light", "テーマ: ライト")),
                             ("dark", L("Theme: Dark", "テーマ: ダーク")),
                             ("oled", L("Theme: OLED black", "テーマ: OLEDブラック"))):
            options_menu.add_radiobutton(
                label=label, variable=self.theme, value=value,
                command=self.apply_theme)
        options_menu.add_separator()
        for algo, label in (("classic", L("Auto algorithm: Classic",
                                          "自動アルゴリズム: クラシック")),
                            ("precise", L("Auto algorithm: Precise",
                                          "自動アルゴリズム: 精密")),
                            ("gentle", L("Auto algorithm: Gentle",
                                         "自動アルゴリズム: 穏やか"))):
            options_menu.add_radiobutton(
                label=label, variable=self.auto_algorithm,
                value=algo, command=lambda a=algo:
                self._set_auto_algorithm(a))
        bar.add_cascade(label=L("Options", "オプション"), menu=options_menu)

        help_menu = tk.Menu(bar, tearoff=0)
        help_menu.add_command(label=L("Keyboard shortcuts", "キーボードショートカット"),
                              command=self.shortcuts)
        help_menu.add_command(label=L("Reading the graph", "グラフの読み方"),
                              command=self.graph_help)
        help_menu.add_command(label=L("Wiki / documentation", "Wiki / ドキュメント"),
                              command=lambda: webbrowser.open(
                                  "https://github.com/Ryan10123/"
                                  "kinect-vmd-polish/wiki"))
        help_menu.add_command(label=L("Check for updates", "アップデートを確認"),
                              command=lambda: self.check_for_updates())
        help_menu.add_command(label=L("About Kinect VMD Polish", "Kinect VMD Polish について"),
                              command=self.about)
        bar.add_cascade(label=L("Help", "ヘルプ"), menu=help_menu)

        self.menubar = bar
        self.config(menu=bar)

    def graph_help(self):
        messagebox.showinfo(
            self._t("Reading the graph"),
            self._t(
                "Left to right is frames; up and down is height.\n\n"
                "Teal line: the floor (height 0). Feet should touch "
                "it, not sink under it.\n"
                "Orange dashed line: your floor-level clamp.\n"
                "White line: body center height. Smooth wave is "
                "good; spikes are tracking errors, flat stretches "
                "are frozen tracking.\n"
                "Orange line: left foot. Blue line: right foot.\n"
                "Thick bars along the bottom: when each foot is "
                "planted. Its line should sit flat on the floor "
                "during its bar.\n"
                "Amber bands: frozen sections. Pink bands: cuts. "
                "Dark red edges: outside Start/End.\n\n"
                "Hover shows the frame number. Scroll zooms, drag "
                "pans, double-click resets.\n\n"
                "Auto gets you close, but manual adjustment may be "
                "required for optimal results."))

    def shortcuts(self):
        if self.cfg.get("lang") == "ja":
            messagebox.showinfo(
                "キーボードショートカット",
                "Ctrl+O  モーションを開く\n"
                "Ctrl+S  修正モーションを保存\n"
                "Ctrl+B  一括修正\n"
                "Ctrl+Z  カットを元に戻す\n"
                "Ctrl+Y / Ctrl+Shift+Z  カットをやり直す\n\n"
                "矢印キーでスライダー、値ボックス、カットボックスを調整します。\n"
                "Shift + 矢印キーで10ステップ動きます。\n\n"
                "グラフ: スクロールでズーム、ドラッグで移動、ダブルクリックでリセット。\n"
                "Ctrl+クリックでカット開始、Ctrl+Shift+クリックでカット終了を設定します。")
            return
        messagebox.showinfo(
            "Keyboard shortcuts",
            "Ctrl+O  Open motion\n"
            "Ctrl+S  Save cleaned motion\n"
            "Ctrl+B  Batch clean\n"
            "Ctrl+Z  Undo cut\n"
            "Ctrl+Y / Ctrl+Shift+Z  Redo cut\n\n"
            "Arrow keys adjust the focused slider, value box, or cut box.\n"
            "Shift + arrow key moves ten steps.\n\n"
            "Graph: scroll to zoom, drag to pan, double-click to reset.\n"
            "Ctrl+click sets the cut start frame; Ctrl+Shift+click sets the cut end.")

    def about(self):
        if self.cfg.get("lang") == "ja":
            messagebox.showinfo(
                "Kinect VMD Polish について",
                f"{self.title()}\n\nKinectでキャプチャしたMikuMikuDanceの"
                "モーション (.vmd) を修正します: "
                "トリミング、区間カット、足の高さ補正、床への沈み込み防止、"
                "ジッターのスムージング、キーフレーム間引き。\n\n"
                "元のファイルは確認なしに上書きされません。")
            return
        messagebox.showinfo(
            "About Kinect VMD Polish",
            f"{self.title()}\n\nClean up a Kinect-captured MikuMikuDance "
            "motion (.vmd) file: "
            "trim, cut sections, lift feet, keep heels out of the floor, "
            "smooth jitter, and thin keyframes.\n\n"
            "Original files are never overwritten unless you confirm it.\n\n"
            "Icon: Lucide \"footprints\" (ISC License, lucide.dev).")

    def apply_theme(self):
        """Dark/light theme (Ryan, 2026-12-28): walk every
        widget and repaint from a palette. The graph canvas is
        already dark in both themes, so it is left alone;
        severity-colored labels keep their color, set by draw."""
        theme = self.theme.get()
        pal = {"dark": {"bg": "#1e1e1e", "fg": "#e8e8e8",
                        "field": "#2d2d2d", "button": "#333333",
                        "active": "#3d3d3d", "trough": "#2d2d2d"},
               "oled": {"bg": "#000000", "fg": "#e8e8e8",
                        "field": "#0a0a0a", "button": "#111111",
                        "active": "#1c1c1c", "trough": "#0a0a0a"},
               }.get(theme,
                     {"bg": "#f0f0f0", "fg": "#000000",
                      "field": "#ffffff", "button": "#f0f0f0",
                      "active": "#e5e5e5", "trough": "#e5e5e5"})
        self.cfg["theme"] = theme
        self.cfg["dark_theme"] = theme != "light"
        save_config(self.cfg)

        def paint(widget):
            cls = widget.winfo_class()
            try:
                if cls in ("Frame", "Labelframe", "Toplevel"):
                    widget.config(bg=pal["bg"])
                elif cls == "Label":
                    widget.config(bg=pal["bg"], fg=pal["fg"])
                elif cls in ("Checkbutton", "Radiobutton"):
                    widget.config(bg=pal["bg"], fg=pal["fg"],
                                  activebackground=pal["bg"],
                                  activeforeground=pal["fg"],
                                  selectcolor=pal["field"])
                elif cls == "Canvas":
                    # Graph canvas keeps its own dark bg; the
                    # scroll canvas follows the theme.
                    if widget is not self.canvas:
                        widget.config(bg=pal["bg"])
                elif cls == "Scrollbar":
                    widget.config(bg=pal["button"],
                                  troughcolor=pal["trough"],
                                  activebackground=pal["active"])
                elif cls == "Button":
                    widget.config(bg=pal["button"], fg=pal["fg"],
                                  activebackground=pal["active"],
                                  activeforeground=pal["fg"])
                elif cls in ("Entry", "Listbox", "Text", "Spinbox"):
                    widget.config(bg=pal["field"], fg=pal["fg"],
                                  insertbackground=pal["fg"])
                elif cls == "Scale":
                    widget.config(bg=pal["bg"], fg=pal["fg"],
                                  troughcolor=pal["trough"],
                                  activebackground=pal["active"])
                elif cls == "Menu":
                    widget.config(bg=pal["bg"], fg=pal["fg"],
                                  activebackground=pal["active"],
                                  activeforeground=pal["fg"])
            except tk.TclError:
                pass
            for child in widget.winfo_children():
                paint(child)

        paint(self)
        self.config(bg=pal["bg"])
        self.draw()

    def check_for_updates(self, quiet=False):
        """GitHub Releases updater (Ryan, 2026-12-28): check in
        a thread so the UI never blocks on the network, prompt
        only when a newer version exists (or always, when the
        user asked manually)."""
        if getattr(self, "_update_checking", False):
            return
        self._update_checking = True

        def work():
            try:
                release = fetch_latest_release()
                error = None
            except Exception as e:
                release, error = None, e
            self.after(0, lambda: self._update_checked(
                release, error, quiet))

        threading.Thread(target=work, daemon=True).start()

    def _update_checked(self, release, error, quiet):
        self._update_checking = False
        ja = self.cfg.get("lang") == "ja"
        if error is not None or release is None:
            if not quiet:
                messagebox.showwarning(
                    "Kinect VMD Polish",
                    ("アップデートを確認できませんでした。" if ja else
                     "Could not check for updates"
                     + (f": {error}" if error else
                        " (no release found).")))
            return
        if _version_tuple(release["version"]) \
                <= _version_tuple(VERSION):
            if not quiet:
                messagebox.showinfo(
                    "Kinect VMD Polish",
                    f"最新バージョンです (v{VERSION})。" if ja else
                    f"You're on the latest version (v{VERSION}).")
            return
        notes = (release.get("notes") or "").strip()
        if len(notes) > 600:
            notes = notes[:600] + "…"
        prompt = (
            f"v{release['version']} が利用可能です "
            f"(現在 v{VERSION})。\n\n{notes}\n\n"
            "今すぐダウンロードして更新しますか？" if ja else
            f"Version {release['version']} is available "
            f"(you have v{VERSION}).\n\n{notes}\n\n"
            "Download and update now? The app will restart.")
        if messagebox.askyesno("Kinect VMD Polish", prompt):
            self._download_and_apply_update(release)

    def _download_and_apply_update(self, release):
        ja = self.cfg.get("lang") == "ja"
        if not getattr(sys, "frozen", False):
            # Running as a script: replacing the .py under a
            # running interpreter is asking for trouble; point
            # at the release instead. The installed exe updates
            # itself in place.
            messagebox.showinfo(
                "Kinect VMD Polish",
                "スクリプト実行中は自動更新できません。GitHubリリースから新しいバージョンを取得してください。" if ja else
                "Auto-update works in the installed app. "
                f"Get v{release['version']} from "
                f"https://github.com/{UPDATE_REPO}/releases")
            return
        exe = os.path.abspath(sys.executable)
        dest = exe + ".new"
        win = tk.Toplevel(self)
        win.title("Kinect VMD Polish")
        win.resizable(False, False)
        label = tk.Label(
            win, text="アップデートをダウンロード中…" if ja
            else "Downloading update…", padx=16, pady=12)
        label.pack()
        win.transient(self)
        win.grab_set()
        self._center_dialog(win)

        def progress(done, total):
            if total:
                pct = int(100 * done / total)
                self.after(0, lambda: label.config(
                    text=f"Downloading update… {pct}%"))

        def work():
            try:
                download_update(release, dest, progress=progress)
                error = None
            except Exception as e:
                error = e
            self.after(0, lambda: self._apply_update(
                exe, dest, error, win))

        threading.Thread(target=work, daemon=True).start()

    def _apply_update(self, exe, dest, error, win):
        ja = self.cfg.get("lang") == "ja"
        try:
            win.grab_release()
        except Exception:
            pass
        win.destroy()
        if error is not None:
            messagebox.showerror(
                "Kinect VMD Polish",
                ("アップデートに失敗しました: " if ja else
                 "Update failed: ") + str(error))
            return
        # The running exe is locked, so a helper batch waits
        # for this process to exit, swaps the file, relaunches.
        helper = os.path.join(
            tempfile.gettempdir(), "kinect-vmd-polish-update.bat")
        with open(helper, "w", encoding="utf-8") as fh:
            fh.write(
                "@echo off\r\n"
                ":wait\r\n"
                f'tasklist /FI "PID eq {os.getpid()}" 2>nul '
                "| find \""
                f"{os.getpid()}\" >nul\r\n"
                "if not errorlevel 1 (\r\n"
                "  timeout /t 1 /nobreak >nul\r\n"
                "  goto wait\r\n"
                ")\r\n"
                # Let the old process finish cleaning its
                # PyInstaller temp dir before relaunching;
                # starting instantly raced it once (DLL error).
                "timeout /t 2 /nobreak >nul\r\n"
                ":move\r\n"
                f'move /y "{dest}" "{exe}" >nul\r\n'
                "if errorlevel 1 (\r\n"
                "  timeout /t 1 /nobreak >nul\r\n"
                "  goto move\r\n"
                ")\r\n"
                # Clear PyInstaller onefile env vars inherited
                # from the old process; otherwise the new exe
                # looks for its DLL in the old temp dir.
                "set _MEIPASS=\r\n"
                "set _PYI_APPLICATION_HOME_DIR=\r\n"
                "set _PYI_ARCHIVE_FILE=\r\n"
                "set _PYI_PARENT_PROCESS_LEVEL=\r\n"
                f'start "" "{exe}"\r\n'
                'del "%~f0"\r\n')
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("_MEI", "_PYI", "PYINSTALLER"))}
        subprocess.Popen(
            ["cmd", "/c", helper], env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.on_close()

    def load_path(self, p):
        try:
            parsed = read_vmd(p)
            _, _, _, self.series, self.last, self.center_pos = parsed
            # Seed the parse cache so the verdict/Auto do not
            # re-read the file they just loaded.
            self._src_cache = (
                (p, os.path.getmtime(p), os.path.getsize(p)), parsed)
        except Exception as e:
            messagebox.showerror("Kinect VMD Polish", f"Could not open that file:\n{e}")
            return
        self.src.set(p)
        self.cfg["last_dir"] = os.path.dirname(p)
        recent = [p] + [r for r in self.cfg.get("recent", []) if r != p]
        self.cfg["recent"] = recent[:8]
        save_config(self.cfg)
        self.refresh_recent()
        self.start_scale.config(to=self.last)
        self.end_scale.config(to=self.last)
        self.start.set(0); self.end.set(self.last)
        self.cuts = []; self.cuts_undo = []; self.cuts_redo = []; self.view = None
        self.hover_frame = None
        try:
            self.auto_end_mark = self.auto_end()
        except Exception:
            self.auto_end_mark = None
        self.refresh_cuts()

    def _t(self, text):
        """UI string in the current language (graph/dialog text is
        drawn fresh, so the widget walk in apply_language misses it)."""
        return JA.get(text, text) if self.cfg.get("lang") == "ja" else text

    def toggle_language(self):
        self.cfg["lang"] = "ja" if self.cfg.get("lang") != "ja" else "en"
        save_config(self.cfg)
        self.apply_language()

    def apply_language(self):
        table = JA if self.cfg.get("lang") == "ja" else EN
        def walk(widget):
            try:
                text = widget.cget("text")
            except Exception:
                text = None
            if text in table:
                widget.config(text=table[text])
            for child in widget.winfo_children():
                walk(child)
        walk(self)
        if hasattr(self, "cut_list"):
            self.refresh_cuts()
        if hasattr(self, "menubar"):
            self.build_menus()
        self._update_barefoot_hint()
        self.draw()

    def _current_geometry(self):
        """(width, height, x, y) as geometry() reports it.
        winfo_rootx/y include the title-bar offset, so feeding
        them back into geometry() would drift the window every
        launch; parse the position from geometry() instead."""
        import re
        match = re.match(r"(\d+)x(\d+)([+-]\d+)([+-]\d+)",
                         self.geometry())
        if match:
            return tuple(int(v) for v in match.groups())
        return (self.winfo_width(), self.winfo_height(),
                self.winfo_x(), self.winfo_y())

    def _capture_geometry_baseline(self):
        """Remember the geometry the window opened with (responsive
        default or clamped restore). Only a later change from this
        baseline counts as a user resize/move worth persisting:
        a fresh idle launch used to freeze the responsive default
        as saved geometry, and opening on a smaller screen
        permanently overwrote the saved geometry with the clamped
        restore."""
        if getattr(self, "_geometry_baseline", None) is None:
            try:
                if self.state() == "normal":
                    self._geometry_baseline = \
                        self._current_geometry()
            except Exception:
                pass

    def _remember_geometry(self):
        self._geometry_job = None
        try:
            if self.state() != "normal":
                return  # do not remember maximized/iconified size
            baseline = getattr(self, "_geometry_baseline", None)
            if baseline is None:
                return  # never settled; nothing user-chosen yet
            current = self._current_geometry()
            if current == baseline:
                self._geometry_user_changed = False
                return  # idle/clamped restore: keep saved geometry
            width, height, win_x, win_y = current
            if width <= 1 or height <= 1:
                return
            self.cfg.update(width=width, height=height,
                            x=win_x, y=win_y,
                            geometry_saved=True)
            save_config(self.cfg)
            self._geometry_baseline = current
            self._geometry_user_changed = False
        except Exception:
            pass

    def _layout_content(self, width=None):
        """Cap the header and Easy-mode blocks at
        MAX_CONTENT_WIDTH and center them with side padding, so
        maximizing does not stretch their buttons across the
        whole screen. The graph is not capped."""
        if width is None:
            width = self.winfo_width()
        padx = _content_padx(width)
        wrap = max(min(int(width), MAX_CONTENT_WIDTH) - 32, 200)
        for name in ("verdict", "easy_verdict"):
            label = getattr(self, name, None)
            if label is not None:
                try:
                    label.config(wraplength=wrap)
                except Exception:
                    pass
        if getattr(self, "_content_padx_applied", None) == padx:
            return
        self._content_padx_applied = padx
        header = getattr(self, "header", None)
        if header is not None:
            header.grid_configure(padx=padx)
        easy = getattr(self, "easy_frame", None)
        # Only in Easy mode: grid_configure on a grid_remove()d
        # frame would put it back on screen. (winfo_ismapped is
        # still False right after grid(), so check the mode.)
        if easy is not None and self.easy_mode.get():
            easy.grid_configure(padx=padx)

    def _layout_controls(self, event):
        """Size/center the controls frame inside its scroll
        canvas: full width on narrow windows, capped at
        MAX_CONTENT_WIDTH and centered on wide ones."""
        width = _content_width(event.width)
        x = max((event.width - width) // 2, 0)
        self._scroll.coords(self._scroll_window, x, 0)
        self._scroll.itemconfigure(self._scroll_window, width=width)
        self._update_scrollregion()

    def _update_scrollregion(self):
        # Explicit region starting at (0, 0): bbox("all") would
        # start at the centered frame's x offset, and the canvas
        # would shift its view to that offset, undoing the
        # centering.
        try:
            width = max(self._scroll.winfo_width(), 1)
            height = max(self.controls.winfo_reqheight(), 1)
            self._scroll.configure(scrollregion=(0, 0, width, height))
        except Exception:
            pass

    def _geometry_changed(self, event):
        # Remember size/position across launches, debounced so a
        # drag-resize does not write the settings file per pixel;
        # saving on change (not only on close) means it survives
        # the window being killed. Only an actual change from the
        # opening baseline counts (see _capture_geometry_baseline).
        if event.widget is not self:
            return
        self._layout_content(event.width)
        baseline = getattr(self, "_geometry_baseline", None)
        if baseline is None:
            return
        try:
            if self._current_geometry() == baseline:
                self._geometry_user_changed = False
                return
        except Exception:
            return
        self._geometry_user_changed = True
        if getattr(self, "_geometry_job", None) is not None:
            try:
                self.after_cancel(self._geometry_job)
            except Exception:
                pass
        self._geometry_job = self.after(600, self._remember_geometry)

    def _center_dialog(self, win):
        """Center a Toplevel on the main window, clamped on-screen."""
        try:
            win.update_idletasks()
            width = max(win.winfo_reqwidth(), win.winfo_width())
            height = max(win.winfo_reqheight(), win.winfo_height())
            x, y = _dialog_position(
                self.winfo_rootx(), self.winfo_rooty(),
                self.winfo_width(), self.winfo_height(),
                width, height, self.winfo_screenwidth(),
                self.winfo_screenheight())
            win.geometry(f"+{x}+{y}")
            win.lift()
            win.focus_force()
        except Exception:
            pass

    def _persist_write_note(self):
        # Options-menu / Settings toggle: save immediately so it
        # survives even if the window is killed (it used to reset
        # to on every launch).
        self.cfg["write_note"] = bool(self.write_note.get())
        save_config(self.cfg)

    def on_close(self):
        self._remember_geometry()
        self.cfg.update(guide=self.guide.get(), theme=self.theme.get(), dark_theme=self.theme.get() != 'light', easy_mode=bool(self.easy_mode.get()), barefoot=bool(self.barefoot.get()), write_note=bool(self.write_note.get()), smooth=self.smooth.get(), thin=self.thin.get(), center_lift=self.center_lift.get(),
                        **{"raise": self.raise_by.get(),
                           "floor": self.floor.get(),
                           "speed": self.speed.get(),
                           "stabilize": self.stabilize.get(),
                           "loop_fade": self.loop_fade.get(),
                           "despike": self.despike.get(),
                           "mirror": bool(self.mirror.get()),
                           "smart_thin": bool(self.smart_thin.get()),
                           "linear_interp": bool(
                               self.linear_interp.get()),
                           "strip_single": bool(
                               self.strip_single.get()),
                           "rename_model": bool(
                               self.rename_model.get())})
        save_config(self.cfg)
        self.destroy()

    def settings(self):
        if getattr(self, "_settings_win", None) is not None and self._settings_win.winfo_exists():
            self._settings_win.lift()
            self._settings_win.focus_force()
            return
        win = tk.Toplevel(self)
        self._settings_win = win
        win.title(self._t("Settings"))
        win.resizable(False, False)
        raise_v = tk.StringVar(value=str(self.raise_by.get()))
        floor_v = tk.StringVar(value=str(self.floor.get()))
        guide_v = tk.BooleanVar(value=self.guide.get())
        easy_v = tk.BooleanVar(value=self.cfg.get('easy_mode', False))
        note_v = tk.BooleanVar(value=self.cfg.get('write_note', True))
        rows = [(self._t("Default foot lift"), raise_v), (self._t("Default floor level"), floor_v)]
        for i, (label, var) in enumerate(rows):
            tk.Label(win, text=label, anchor="w").grid(row=i, column=0, sticky="w", padx=8, pady=4)
            tk.Entry(win, textvariable=var, width=8).grid(row=i, column=1, padx=8)
        tk.Checkbutton(win, text=self._t("Show graph guide"), variable=guide_v).grid(
            row=2, column=0, columnspan=2, sticky="w", padx=8)
        tk.Checkbutton(win, text=self._t("Easy mode"), variable=easy_v).grid(
            row=3, column=0, columnspan=2, sticky="w", padx=8)
        tk.Checkbutton(
            win, text=self._t(
                "Write a settings note (.txt) beside each saved motion"),
            variable=note_v).grid(
            row=4, column=0, columnspan=2, sticky="w", padx=8)
        tk.Label(win, text=f"{self._t('Settings file:')} {CONFIG}",
                 fg="#666", wraplength=420, justify="left",
                 anchor="w").grid(
            row=5, column=0, columnspan=2, sticky="ew",
            padx=8, pady=4)
        def apply():
            try:
                raise_value = float(raise_v.get())
                floor_value = float(floor_v.get())
            except (TypeError, ValueError):
                messagebox.showwarning(
                    "Settings", "Default foot lift and floor level "
                    "must be numbers.", parent=win)
                return
            if not (math.isfinite(raise_value) and math.isfinite(floor_value)):
                messagebox.showwarning(
                    "Settings", "Default foot lift and floor level "
                    "must be finite numbers.", parent=win)
                return
            raise_value = min(max(raise_value, 0), 10)
            floor_value = min(max(floor_value, -10), 5)
            self.cfg.update({"raise": raise_value, "floor": floor_value,
                             "guide": guide_v.get(),
                             "easy_mode": bool(easy_v.get()),
                             "write_note": bool(note_v.get())})
            save_config(self.cfg)
            self.raise_by.set(raise_value)
            self.floor.set(floor_value)
            self.guide.set(guide_v.get())
            self.easy_mode.set(bool(easy_v.get()))
            self.write_note.set(bool(note_v.get()))
            self.apply_easy_mode()
            win.destroy()
        self._reset_popups_btn = tk.Button(
            win, text=self._t("Reset popup preferences"),
            command=lambda: self.reset_popup_preferences(win))
        self._reset_popups_btn.grid(
            row=6, column=0, columnspan=2, sticky="ew", padx=8)
        tk.Button(win, text=self._t("Save"), command=apply).grid(
            row=7, column=0, sticky="ew", padx=8, pady=8)
        tk.Button(win, text=self._t("Cancel"), command=win.destroy).grid(
            row=7, column=1, sticky="ew", padx=8, pady=8)
        win.bind("<Escape>", lambda e: win.destroy())
        win.bind("<Return>", lambda e: apply())
        self._center_dialog(win)
        # Modal: header changes (Easy/Barefoot toggles) made while
        # Settings was open used to be silently reverted by Save,
        # which wrote back the values captured at open.
        win.transient(self)
        win.grab_set()

    def slider(self, label, var, lo, hi, row, res=1, auto=None):
        # Right-aligned so short labels ("Foot lift") sit next to
        # their slider instead of far left of the label column
        tk.Label(self.controls, text=label, anchor="e").grid(row=row, column=0, sticky="e", padx=8)
        scale = tk.Scale(self.controls, variable=var, from_=lo, to=hi, resolution=res,
                         orient="horizontal", length=260, showvalue=False)
        # Stretch with the (capped) controls column instead of
        # floating centered in it with empty space on both sides.
        scale.grid(row=row, column=1, sticky="ew", padx=(0, 8))
        # The entry gets its own text variable: sharing the numeric
        # variable with the scale meant clearing the box to type a
        # new value raised TclError ("can't assign non-numeric value
        # to scale variable") on the first keystroke.
        def fmt(v):
            return str(int(v)) if res == 1 else f"{v:g}"
        entry_var = tk.StringVar(value=fmt(var.get()))
        # Value box and Auto button share one sub-frame so they
        # stay together right after the slider, whatever widths
        # the grid columns around them end up with
        box = tk.Frame(self.controls)
        box.grid(row=row, column=2, columnspan=2, sticky="w")
        entry = tk.Entry(box, textvariable=entry_var, width=7)
        entry.pack(side="left")
        syncing = [False]
        def from_entry(*_):
            if syncing[0]:
                return
            try:
                value = float(entry_var.get())
            except ValueError:
                return  # half-typed text; leave the slider alone
            if not math.isfinite(value):
                return
            value = min(max(value, float(scale.cget("from"))),
                        float(scale.cget("to")))
            syncing[0] = True
            try:
                var.set(int(round(value)) if res == 1 else round(value, 3))
            finally:
                syncing[0] = False
        def to_entry(*_):
            if syncing[0]:
                return
            try:
                text = fmt(var.get())
            except Exception:
                return
            if entry_var.get() != text:
                syncing[0] = True
                try:
                    entry_var.set(text)
                finally:
                    syncing[0] = False
        entry_var.trace_add("write", from_entry)
        var.trace_add("write", to_entry)
        entry.bind("<FocusOut>", lambda e: to_entry())
        def nudge(delta):
            def handler(e):
                step = delta * (10 if e.state & 0x0001 else 1)  # shift = x10
                try:
                    current = var.get()
                except Exception:
                    current = lo
                if not isinstance(current, (int, float)) or not math.isfinite(current):
                    current = lo
                var.set(round(min(max(
                    current + step, float(scale.cget("from"))),
                    float(scale.cget("to"))), 3))
                return "break"
            return handler
        for widget in (scale, entry):
            widget.bind("<Left>", nudge(-res))
            widget.bind("<Right>", nudge(res))
            widget.bind("<Down>", nudge(-res))
            widget.bind("<Up>", nudge(res))
        if auto:
            tk.Button(box, text="Auto", command=auto).pack(
                side="left", padx=(8, 0))
        return scale

    def open_file(self):
        p = filedialog.askopenfilename(parent=self, initialdir=self.cfg.get("last_dir") or None,
            filetypes=[("VMD motion", "*.vmd")])
        if p:
            self.load_path(p)

    def refresh_cuts(self):
        self.cut_list.delete(0, "end")
        for a, b in self.cuts:
            self.cut_list.insert(
                "end", f"フレーム {a} 〜 {b} をカット"
                if self.cfg.get("lang") == "ja" else f"Cut frames {a} to {b}")
        total = sum(b - a + 1 for a, b in self.cuts)
        self.cut_total.config(
            text=(f"{total} フレームをカット" if self.cfg.get("lang") == "ja"
                  else f"{total} frames cut") if total else "")
        self.draw()

    def add_cut(self):
        try:
            a, b = int(self.cut_a.get()), int(self.cut_b.get())
        except ValueError:
            messagebox.showwarning("Kinect VMD Polish", "Enter the first and last frame of the section to cut.")
            return
        if b < a:
            a, b = b, a
        if b < 0 or a > self.last:
            messagebox.showwarning(
                "Kinect VMD Polish",
                f"That section is outside this motion (frames 0 to {self.last}).")
            return
        a, b = max(a, 0), min(b, self.last)
        self._push_undo()
        self.cuts = merge_cuts(self.cuts + [(a, b)])
        self.cut_a.delete(0, "end"); self.cut_b.delete(0, "end")
        self.refresh_cuts()

    def zoom_to_cut(self, e=None):
        sel = self.cut_list.curselection()
        if not sel or sel[0] >= len(self.cuts):
            return
        a, b = self.cuts[sel[0]]
        pad = max((b - a) // 2, 30)
        self.view = (max(a - pad, 0), min(b + pad, max(self.last, b)))
        self.draw()

    def remove_cut(self):
        sel = self.cut_list.curselection()
        if sel:
            self._push_undo()
            del self.cuts[sel[0]]
            self.refresh_cuts()

    def _push_undo(self):
        self.cuts_undo.append(list(self.cuts))
        del self.cuts_undo[:-100]  # cap: snapshots are tiny but unbounded
        self.cuts_redo = []

    def undo_cuts(self):
        if self.cuts_undo:
            self.cuts_redo.append(list(self.cuts))
            self.cuts = self.cuts_undo.pop()
            self.refresh_cuts()

    def redo_cuts(self):
        if self.cuts_redo:
            self.cuts_undo.append(list(self.cuts))
            self.cuts = self.cuts_redo.pop()
            self.refresh_cuts()

    def dynamic_toggled(self):
        if self.dynamic.get() and self.ankle_y is None:
            self.dynamic.set(False)
            messagebox.showwarning(
                "Kinect VMD Polish",
                "Dynamic foot-lock needs a model for ankle height. "
                "Open a model (.pmx) first.")

    def open_model(self):
        p = filedialog.askopenfilename(parent=self, initialdir=self.cfg.get("last_dir") or None,
            filetypes=[("PMX model", "*.pmx")])
        if p:
            self.load_model_path(p)

    def load_model_path(self, p):
        try:
            foot = read_pmx_foot(p, barefoot=bool(self.barefoot.get()))
            ankle = foot["ankle_y"] if foot else None
        except Exception as e:
            self.foot = None
            self.ankle_y = None
            self.dynamic.set(False)
            self.cfg["last_model"] = ""
            save_config(self.cfg)
            self.model_label.config(text=self._t("No model loaded"))
            messagebox.showerror("Kinect VMD Polish", f"Could not open that model:\n{e}")
            return
        self.foot = foot
        self.ankle_y = ankle
        if self.ankle_y is None:
            # do not leave the previous model's label/dynamic state
            # pretending this model loaded
            self.dynamic.set(False)
            self.cfg["last_model"] = ""
            self.model_label.config(text=self._t("No model loaded"))
            messagebox.showwarning("Kinect VMD Polish", "No ankle bones (左足首 / 右足首) found in that model.")
            return
        self.cfg["last_model"] = p
        self.cfg["last_dir"] = os.path.dirname(p)
        models = [p] + [r for r in self.cfg.get("recent_models", [])
                        if r != p]
        self.cfg["recent_models"] = models[:8]
        save_config(self.cfg)
        if hasattr(self, "menubar"):
            self.build_menus()
        self.model_label.config(text=self._model_label_text(p))
        barefoot_line = ""
        if self.barefoot.get():
            barefoot_line = (barefoot_guidance(
                self.foot, self.cfg.get("lang", "en")) + "\n")
        self._update_barefoot_hint()
        messagebox.showinfo("Kinect VMD Polish",
            f"Model loaded. Ankle height: {self.ankle_y:.2f} units, "
            f"sole at {self.foot['sole_y']:.2f}.\n"
            f"{barefoot_line}"
            "Auto floor level and foot-lock will use the sole "
            "geometry and leg reach.")
        # Calculate the feet verdict now that model+motion exist.
        self.draw(immediate=True)

    def _save_fix(self, p):
        return fix(self.src.get(), p, self.start.get(), self.end.get(),
                    self.raise_by.get(), self.floor.get(), self.remove_frozen.get(), self.cuts,
                    self.dynamic.get(), self.ankle_y or 1.0, smooth=self.smooth.get(),
                    thin=self.thin.get(), center_lift=self.center_lift.get(), mirror=self.mirror.get(), speed=self.speed.get(), stabilize=self.stabilize.get(), loop_fade=self.loop_fade.get(), linear_interp=self.linear_interp.get(), strip_single=self.strip_single.get(), despike=self.despike.get(), smart_thin=self.smart_thin.get(), foot=self.foot,
                    model_name=(os.path.splitext(os.path.basename(self.cfg.get('last_model','')))[0] if self.rename_model.get() and self.ankle_y is not None and self.cfg.get('last_model') else None))

    def save(self):
        if not self.src.get():
            messagebox.showwarning("Kinect VMD Polish", "Open a motion file first.")
            return
        try:
            start_value, end_value = self.start.get(), self.end.get()
        except Exception:
            messagebox.showwarning("Kinect VMD Polish", "Start and End frame must be whole numbers.")
            return
        if end_value < start_value:
            messagebox.showwarning("Kinect VMD Polish", "End frame is before Start frame.")
            return
        if start_value < 0 or end_value > self.last:
            messagebox.showwarning(
                "Kinect VMD Polish",
                f"Start/End must be inside this motion (frames 0 to {self.last}).")
            return
        if self.dynamic.get() and self.ankle_y is None:
            messagebox.showwarning(
                "Kinect VMD Polish",
                "Dynamic foot-lock needs a model for ankle height. "
                "Open a model (.pmx) first, or turn foot-lock off.")
            return
        removed = set()
        for a, b in self.cuts:
            removed.update(range(max(a, start_value),
                                 min(b, end_value) + 1))
        if self.remove_frozen.get():
            removed.update(frozen_frames(
                self.series, start_value, end_value,
                center_pos=self.center_pos))
        if end_value - start_value + 1 - len(removed) <= 0:
            if not messagebox.askyesno(
                    "Kinect VMD Polish",
                    "Every frame in the range is cut or frozen, so the "
                    "output would hold only the carried frame-0 pose. "
                    "Save anyway?"):
                return
        suggested = default_output_path(
            self.src.get(),
            self.cfg.get("last_model") if self.ankle_y is not None
            else None)
        out_dir = self.cfg.get("last_output_dir", "")
        p = filedialog.asksaveasfilename(parent=self, defaultextension=".vmd",
            initialdir=out_dir if os.path.isdir(out_dir)
            else os.path.dirname(suggested),
            initialfile=os.path.basename(suggested),
            filetypes=[("VMD motion", "*.vmd")])
        if p and same_path(p, self.src.get()):
            if not messagebox.askyesno(
                    "Kinect VMD Polish",
                    "That is the original file. Overwrite it?\n"
                    "The unedited capture cannot be recovered."):
                return
        if p:
            self.cfg["last_output_dir"] = os.path.dirname(os.path.abspath(p))
            save_config(self.cfg)
            try:
                n = self._save_fix(p)
            except Exception as e:
                messagebox.showerror("Kinect VMD Polish", f"Could not save that motion:\n{e}")
                return
            note = ""
            if self.write_note.get():
                try:
                    note_path = write_settings_note(p, {
                        "version": self.title().replace("Kinect VMD Polish ", ""),
                        "date": datetime.date.today().isoformat(),
                        "source": self.src.get(), "output": p,
                        "start": self.start.get(), "end": self.end.get(),
                        "raise": self.raise_by.get(), "floor": self.floor.get(),
                        "center_lift": self.center_lift.get(),
                        "smooth": self.smooth.get(), "thin": self.thin.get(),
                        "dynamic": self.dynamic.get(),
                        "remove_frozen": self.remove_frozen.get(),
                        "cuts": self.cuts, "mirror": self.mirror.get(),
                        "speed": self.speed.get(),
                        "stabilize": self.stabilize.get(),
                        "loop_fade": self.loop_fade.get(),
                        "linear_interp": self.linear_interp.get(),
                        "strip_single": self.strip_single.get(),
                        "smart_thin": self.smart_thin.get(), "despike": self.despike.get(),
                        "barefoot": bool(self.barefoot.get()),
                        "barefoot_morph": (self.foot.get("barefoot_morph", "")
                                           if self.foot else ""),
                        "model": self.cfg.get("last_model", "")
                        if self.ankle_y is not None else "",
                        "ankle_y": round(self.ankle_y, 3) if self.ankle_y else "",
                        "bone_frames": n})
                    note = f"\nSettings note: {note_path}"
                except Exception:
                    note = ""
            try:
                before = motion_stats(self.src.get())
                after = motion_stats(p)
                summary = (f"\n{before['frames']} -> {after['frames']} frames, "
                           f"{before['file_bytes'] // 1024} -> {after['file_bytes'] // 1024} KB")
            except Exception:
                summary = ""
            messagebox.showinfo("Kinect VMD Polish", f"Saved: {p}\n{n} bone frames written.{summary}{note}")


    def refresh_presets(self):
        menu = self.preset_menu["menu"]
        menu.delete(0, "end")
        for name in ["(none)"] + sorted(self.cfg.get("presets", {})):
            menu.add_command(label=name,
                             command=lambda n=name: self.apply_preset(n))
        if hasattr(self, "menubar"):
            self.build_menus()

    def current_values(self):
        return {"raise": self.raise_by.get(), "floor": self.floor.get(),
                "center_lift": self.center_lift.get(),
                "smooth": self.smooth.get(), "thin": self.thin.get(),
                "dynamic": self.dynamic.get(),
                "remove_frozen": self.remove_frozen.get(),
                "mirror": self.mirror.get(), "speed": self.speed.get(),
                "stabilize": self.stabilize.get(),
                "loop_fade": self.loop_fade.get(),
                "linear_interp": self.linear_interp.get(), "despike": self.despike.get(),
                "smart_thin": self.smart_thin.get(),
                "barefoot": bool(self.barefoot.get()),
                "strip_single": self.strip_single.get()}

    def apply_preset(self, name):
        self.preset_var.set(name)
        values = self.cfg.get("presets", {}).get(name)
        if values is None:
            return
        # an empty preset is a real preset: everything neutral
        values = _clean_preset(values)
        # A partial preset resets everything it does not mention
        # to neutral, raise/floor included (they used to keep the
        # current values while every other setting reset).
        self.raise_by.set(values.get("raise", 0.0))
        self.floor.set(values.get("floor", 0.0))
        self.center_lift.set(values.get("center_lift", 0.0))
        self.smooth.set(values.get("smooth", 0))
        self.thin.set(values.get("thin", 1))
        self.dynamic.set(values.get("dynamic", False))
        self.remove_frozen.set(values.get("remove_frozen", False))
        self.mirror.set(values.get("mirror", False))
        self.speed.set(values.get("speed", 1.0))
        self.stabilize.set(values.get("stabilize", 0.0))
        self.loop_fade.set(values.get("loop_fade", 0))
        self.linear_interp.set(values.get("linear_interp", False))
        self.despike.set(values.get("despike", 0.0))
        self.smart_thin.set(values.get("smart_thin", False))
        self.strip_single.set(values.get("strip_single", False))
        barefoot_value = values.get("barefoot", False)
        if isinstance(barefoot_value, bool) and \
                barefoot_value != bool(self.barefoot.get()):
            self.barefoot.set(barefoot_value)
            self.toggle_barefoot()
        if self.dynamic.get() and self.ankle_y is None:
            self.dynamic.set(False)
            messagebox.showwarning(
                "Kinect VMD Polish",
                "That preset uses dynamic foot-lock, which needs a "
                "model for ankle height. Foot-lock was left off.")
        self.draw()

    def save_preset_btn(self):
        name = simpledialog.askstring("Save preset", "Preset name (for example, the model name):",
            parent=self)
        if name is not None and (not name.strip()
                                 or name.strip() == "(none)"):
            messagebox.showwarning(
                "Save preset", "Give the preset a name first.")
            return
        if name and name.strip() and name.strip() != "(none)":
            if name.strip() in self.cfg.get("presets", {}) and not messagebox.askyesno(
                    "Save preset",
                    f"A preset named {name.strip()!r} already exists. Replace it?"):
                return
            save_preset(self.cfg, name.strip(), self.current_values())
            self.refresh_presets()
            self.preset_var.set(name.strip())

    def delete_preset_btn(self):
        name = self.preset_var.get()
        if name != "(none)" and messagebox.askyesno(
                "Delete preset", f"Delete preset {name!r}?"):
            delete_preset(self.cfg, name)
            self.refresh_presets()
            self.preset_var.set("(none)")

    def rename_preset_btn(self):
        old = self.preset_var.get()
        if old == "(none)":
            messagebox.showwarning("Kinect VMD Polish", "Choose a preset first.")
            return
        new = simpledialog.askstring("Rename preset", "New preset name:",
                                     initialvalue=old, parent=self)
        if new and new.strip() == old:
            return
        if new and new.strip() == "(none)":
            messagebox.showwarning(
                "Rename preset", "That name is reserved.")
            return
        if new and new.strip():
            if rename_preset(self.cfg, old, new.strip()):
                self.refresh_presets()
                self.preset_var.set(new.strip())
            else:
                messagebox.showwarning(
                    "Rename preset",
                    "That name is already used by another preset.")

    def duplicate_preset_btn(self):
        old = self.preset_var.get()
        values = self.cfg.get("presets", {}).get(old)
        if values is None:
            messagebox.showwarning("Kinect VMD Polish", "Choose a preset first.")
            return
        new = simpledialog.askstring("Duplicate preset", "Name for the copy:",
                                     initialvalue=old + " copy", parent=self)
        if new and new.strip() and new.strip() != "(none)":
            if new.strip() in self.cfg.get("presets", {}) and not messagebox.askyesno(
                    "Duplicate preset",
                    f"A preset named {new.strip()!r} already exists. Replace it?"):
                return
            save_preset(self.cfg, new.strip(), values)
            self.refresh_presets()
            self.preset_var.set(new.strip())

    def export_presets(self):
        p = filedialog.asksaveasfilename(parent=self, defaultextension=".json", initialfile="kinect-vmd-polish-presets.json",
            filetypes=[("JSON", "*.json")])
        if p and any(same_path(p, q)
                     for q in [CONFIG] + LEGACY_CONFIGS):
            messagebox.showerror(
                "Kinect VMD Polish",
                "That is the Kinect VMD Polish settings file; exporting there "
                "would replace your settings. Choose another name.")
            return
        if p:
            try:
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(self.cfg.get("presets", {}), f, indent=2,
                              ensure_ascii=False)
            except Exception as e:
                messagebox.showerror("Kinect VMD Polish", f"Could not export presets:\n{e}")
                return
            messagebox.showinfo("Kinect VMD Polish",
                                f"Exported {len(self.cfg.get('presets', {}))} presets.")

    def import_presets(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("JSON", "*.json")])
        if not p:
            return
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(
                    f, object_pairs_hook=_reject_duplicate_keys)
            clean, error = _parse_preset_import(data)
            if error:
                raise ValueError(error)
        except Exception as e:
            messagebox.showerror("Kinect VMD Polish", f"Could not import presets:\n{e}")
            return
        if not isinstance(self.cfg.get("presets"), dict):
            self.cfg["presets"] = {}
        clashes = [n for n in clean if n in self.cfg["presets"]]
        if clashes and not messagebox.askyesno(
                "Import presets",
                "Replace existing preset(s): " + ", ".join(clashes) + "?"):
            return
        self.cfg["presets"].update(clean)
        save_config(self.cfg)
        self.refresh_presets()
        messagebox.showinfo("Kinect VMD Polish", f"Imported {len(clean)} presets.")

    def batch_folder(self):
        """Clean every .vmd in a folder with current settings."""
        folder = filedialog.askdirectory(
            parent=self, title="Folder of motion files to clean")
        if not folder:
            return
        paths = sorted(
            os.path.join(folder, name) for name in os.listdir(folder)
            if name.lower().endswith(".vmd")
            and "_fixed" not in name.lower())
        if not paths:
            messagebox.showinfo(
                "Batch clean folder",
                "No .vmd files in that folder.")
            return
        if messagebox.askyesno(
                "Batch clean folder",
                f"Clean {len(paths)} motion file(s) in:\n{folder}\n\n"
                "Outputs land next to each source as _fixed.vmd; "
                "originals are never overwritten."):
            self.batch(paths=paths)

    def _handle_dropped(self, paths):
        vmds = [p for p in paths if p.lower().endswith(".vmd")]
        pmxs = [p for p in paths if p.lower().endswith(".pmx")]
        for p in pmxs[:1]:
            self.load_model_path(p)
        if len(vmds) == 1:
            self.load_path(vmds[0])
        elif len(vmds) > 1:
            if messagebox.askyesno(
                    "Batch clean",
                    f"Clean {len(vmds)} dropped motion files with "
                    "the current settings?"):
                self.batch(paths=vmds)

    def _enable_drag_drop(self):
        """Windows Explorer drag-and-drop via WM_DROPFILES.
        No-op elsewhere; failures never block startup."""
        if os.name != "nt":
            return
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            hwnd = self.winfo_id()
            shell32.DragAcceptFiles(hwnd, True)
            WNDPROC = ctypes.WINFUNCTYPE(
                ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
                wintypes.WPARAM, wintypes.LPARAM)
            GWLP_WNDPROC = -4
            user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
            user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
            old_proc = user32.GetWindowLongPtrW(hwnd, GWLP_WNDPROC)
            WM_DROPFILES = 0x0233

            def wndproc(h, msg, wparam, lparam):
                if msg == WM_DROPFILES:
                    try:
                        count = shell32.DragQueryFileW(
                            wparam, 0xFFFFFFFF, None, 0)
                        paths = []
                        for i in range(count):
                            length = shell32.DragQueryFileW(
                                wparam, i, None, 0)
                            buf = ctypes.create_unicode_buffer(
                                length + 1)
                            shell32.DragQueryFileW(
                                wparam, i, buf, length + 1)
                            paths.append(buf.value)
                        shell32.DragFinish(wparam)
                        self.after(0, lambda: self._handle_dropped(
                            paths))
                    except Exception:
                        pass
                    return 0
                return user32.CallWindowProcW(
                    old_proc, h, msg, wparam, lparam)

            self._drop_wndproc = WNDPROC(wndproc)
            user32.SetWindowLongPtrW(
                hwnd, GWLP_WNDPROC,
                ctypes.cast(self._drop_wndproc,
                            ctypes.c_void_p).value)
        except Exception:
            pass

    def append_btn(self):
        if not self.src.get():
            messagebox.showwarning("Kinect VMD Polish", "Open a motion file first.")
            return
        extra = filedialog.askopenfilename(parent=self, title="Motion to append after the current one",
            filetypes=[("VMD motion", "*.vmd")])
        if not extra:
            return
        suggested = default_output_path(
            self.src.get(),
            self.cfg.get("last_model") if self.ankle_y is not None
            else None)
        dst = filedialog.asksaveasfilename(parent=self, defaultextension=".vmd", initialdir=os.path.dirname(suggested),
            initialfile=os.path.basename(suggested),
            filetypes=[("VMD motion", "*.vmd")])
        if not dst:
            return
        if same_path(dst, self.src.get()) or same_path(dst, extra):
            messagebox.showwarning("Kinect VMD Polish",
                                   "Choose a different output file; originals are kept.")
            return
        try:
            n = append_motion(self.src.get(), extra, dst)
        except Exception as e:
            messagebox.showerror("Kinect VMD Polish", f"Could not append that motion:\n{e}")
            return
        messagebox.showinfo("Kinect VMD Polish", f"Saved: {dst}\n{n} bone frames written.")

    def load_note(self):
        p = filedialog.askopenfilename(parent=self, title="Settings note to load",
            filetypes=[("Settings note", "*_settings.txt"), ("Text", "*.txt")])
        if not p:
            return
        try:
            info = read_settings_note(p)
        except Exception as e:
            messagebox.showerror("Kinect VMD Polish", f"Could not read that note:\n{e}")
            return
        mapping = {"start": self.start, "end": self.end,
                   "raise": self.raise_by, "floor": self.floor,
                   "center_lift": self.center_lift, "smooth": self.smooth,
                   "thin": self.thin, "dynamic": self.dynamic,
                   "remove_frozen": self.remove_frozen,
                   "mirror": self.mirror, "speed": self.speed,
                   "stabilize": self.stabilize, "loop_fade": self.loop_fade,
                   "linear_interp": self.linear_interp,
                   "strip_single": self.strip_single,
                   "barefoot": self.barefoot,
                   "smart_thin": self.smart_thin, "despike": self.despike}
        applied = 0
        if info.get("end") == "full":
            info["end"] = self.last
        model_path = info.get("model")
        if isinstance(model_path, str) and model_path \
                and os.path.exists(model_path) \
                and model_path != self.cfg.get("last_model"):
            self.load_model_path(model_path)
        bool_keys = {"dynamic", "remove_frozen", "mirror",
                     "linear_interp", "strip_single", "smart_thin",
                     "barefoot"}
        int_keys = {"start", "end", "smooth", "thin", "loop_fade"}
        for key, var in mapping.items():
            if key not in info:
                continue
            value = info[key]
            if key in bool_keys:
                if not isinstance(value, bool):
                    continue
            elif key in int_keys:
                if not isinstance(value, int) or isinstance(value, bool):
                    continue
                if key == "start":
                    value = min(max(value, 0), self.last)
                elif key == "end":
                    value = min(max(value, 0), self.last)
                elif key == "smooth":
                    value = min(max(value, 0), 4)
                elif key == "thin":
                    value = min(max(value, 1), 10)
                elif key == "loop_fade":
                    value = min(max(value, 0), 90)
            else:
                if not isinstance(value, (int, float)) \
                        or isinstance(value, bool) \
                        or not math.isfinite(value):
                    continue
                if key == "speed":
                    value = min(max(value, 0.25), 2.0)
                if key == "stabilize":
                    value = min(max(value, 0.0), 1.0)
                if key == "despike":
                    value = min(max(value, 0.0), 1.0)
                if key == "raise":
                    value = min(max(value, 0.0), 10.0)
                if key == "floor":
                    value = min(max(value, -10.0), 5.0)
                if key == "center_lift":
                    value = min(max(value, -5.0), 5.0)
            try:
                var.set(value); applied += 1
            except Exception:
                pass
        if self.dynamic.get() and self.ankle_y is None:
            self.dynamic.set(False)
        if bool(self.barefoot.get()) != bool(
                self.cfg.get("barefoot", False)):
            self.toggle_barefoot()
        try:
            if self.end.get() < self.start.get():
                self.end.set(self.start.get())
        except Exception:
            pass
        if isinstance(info.get("cuts"), list):
            valid = []
            for c in info["cuts"]:
                if (isinstance(c, (list, tuple)) and len(c) == 2
                        and all(isinstance(v, int)
                                and not isinstance(v, bool) for v in c)):
                    a, b = max(min(c), 0), min(max(c), self.last)
                    if a <= b:
                        valid.append((a, b))
            self._push_undo()
            self.cuts = merge_cuts(valid)
            self.refresh_cuts()
        self.draw()
        messagebox.showinfo("Kinect VMD Polish", f"Applied {applied} settings from the note.")

    def reset_settings(self):
        self.start.set(0)
        self.end.set(self.last)
        self.raise_by.set(self.cfg['raise'])
        self.floor.set(self.cfg['floor'])
        self.center_lift.set(0.0)
        self.smooth.set(self.cfg.get('smooth', 0)); self.thin.set(1); self.speed.set(1.0)
        self.stabilize.set(0.0); self.loop_fade.set(0)
        self.dynamic.set(False); self.remove_frozen.set(False)
        self.mirror.set(False); self.linear_interp.set(False)
        self.strip_single.set(False); self.rename_model.set(False); self.despike.set(0.0)
        self.smart_thin.set(False); self.contact_marks.set(True)
        if self.barefoot.get():
            self.barefoot.set(False)
            self.toggle_barefoot()
        self.write_note.set(True); self.guide.set(self.cfg.get("guide", True))
        self.preset_var.set("(none)")
        self.cut_a.delete(0, "end"); self.cut_b.delete(0, "end")
        self.view = None; self.hover_frame = None
        self._push_undo()
        self.cuts = []
        self.refresh_cuts()
        self.draw()

    def save_graph(self):
        if not self.series:
            messagebox.showwarning("Kinect VMD Polish", "Open a motion file first.")
            return
        p = filedialog.asksaveasfilename(parent=self, defaultextension=".ps", initialfile="kinect-vmd-polish-graph.ps",
            filetypes=[("PostScript image", "*.ps")])
        if p:
            try:
                result = self.canvas.postscript(file=p, colormode="color")
                if result and not os.path.exists(p):
                    raise OSError(str(result))
            except Exception as e:
                messagebox.showerror("Kinect VMD Polish", f"Could not save the graph:\n{e}")
                return
            messagebox.showinfo("Kinect VMD Polish", f"Graph saved: {p}")

    def stats(self):
        if not self.src.get():
            messagebox.showwarning("Kinect VMD Polish", "Open a motion file first.")
            return
        try:
            st = motion_stats(self.src.get())
        except Exception as e:
            messagebox.showerror("Kinect VMD Polish", f"Could not read that motion:\n{e}")
            return
        if self.cfg.get("lang") == "ja":
            lines = [
                f"長さ: {st['frames']} フレーム (30fpsで {st['seconds']} 秒)",
                f"ボーンフレーム: {st['bone_frames']} ({st['bones']} ボーン)",
                f"トラッキングボーン: {len(st['tracked'])}",
                f"静止フレーム: {st['frozen_frames']}",
                f"足IK中央値の高さ: {st['ik_median']} (最低 {st['ik_min']})",
                f"センター移動量: {st['center_travel']} ユニット",
                f"ファイルサイズ: {st['file_bytes'] / 1024:.0f} KB",
            ]
            messagebox.showinfo("モーション情報", "\n".join(lines))
            return
        lines = [
            f"Length: {st['frames']} frames ({st['seconds']} seconds at 30 fps)",
            f"Bone frames: {st['bone_frames']} across {st['bones']} bones",
            f"Tracked bones: {len(st['tracked'])}",
            f"Frozen frames: {st['frozen_frames']}",
            f"Foot IK median height: {st['ik_median']} (lowest {st['ik_min']})",
            f"Center travel: {st['center_travel']} units",
            f"File size: {st['file_bytes'] / 1024:.0f} KB",
        ]
        messagebox.showinfo("Motion stats", "\n".join(lines))

    def batch(self, paths=None):
        try:
            if self.end.get() < self.start.get() or self.start.get() < 0:
                messagebox.showwarning(
                    "Kinect VMD Polish", "Start/End frame range is not valid.")
                return
        except Exception:
            messagebox.showwarning(
                "Kinect VMD Polish", "Start and End frame must be whole numbers.")
            return
        if self.dynamic.get() and self.ankle_y is None:
            messagebox.showwarning(
                "Kinect VMD Polish",
                "Dynamic foot-lock needs a model for ankle height. "
                "Open a model (.pmx) first, or turn foot-lock off.")
            return
        if paths is None:
            paths = filedialog.askopenfilenames(parent=self, title="Select motion files to clean with the current settings",
                filetypes=[("VMD motion", "*.vmd")])
        if not paths:
            return
        # End untouched at the loaded file's last frame means "to the
        # end" for every file, not "truncate to this file's length"
        batch_end = None if self.end.get() >= self.last else self.end.get()
        results = batch_fix(
            paths, self.start.get(), batch_end, self.raise_by.get(),
            self.floor.get(),
            output_model_name=(self.cfg.get("last_model")
                               if self.ankle_y is not None else None),
            remove_frozen=self.remove_frozen.get(),
            cuts=self.cuts, dynamic=self.dynamic.get(),
            ankle_y=self.ankle_y or 1.0, smooth=self.smooth.get(),
            model_name=(os.path.splitext(os.path.basename(
                self.cfg.get("last_model", "")))[0]
                if self.rename_model.get() and self.ankle_y is not None
                else None),
            thin=self.thin.get(), center_lift=self.center_lift.get(), mirror=self.mirror.get(), speed=self.speed.get(), stabilize=self.stabilize.get(), loop_fade=self.loop_fade.get(), linear_interp=self.linear_interp.get(), strip_single=self.strip_single.get(), despike=self.despike.get(), smart_thin=self.smart_thin.get(), foot=self.foot)
        if self.write_note.get():
            for src, dst, info in results:
                if dst:
                    try:
                        write_settings_note(dst, {
                            "version": self.title().replace("Kinect VMD Polish ", ""),
                            "date": datetime.date.today().isoformat(),
                            "source": src, "output": dst,
                            "start": self.start.get(),
                            "end": batch_end if batch_end is not None else "full",
                            "raise": self.raise_by.get(),
                            "floor": self.floor.get(),
                            "center_lift": self.center_lift.get(),
                            "smooth": self.smooth.get(),
                            "thin": self.thin.get(),
                            "dynamic": self.dynamic.get(),
                            "remove_frozen": self.remove_frozen.get(),
                            "cuts": self.cuts, "mirror": self.mirror.get(),
                            "speed": self.speed.get(),
                            "stabilize": self.stabilize.get(),
                            "loop_fade": self.loop_fade.get(),
                            "linear_interp": self.linear_interp.get(),
                            "strip_single": self.strip_single.get(),
                        "smart_thin": self.smart_thin.get(), "despike": self.despike.get(),
                            "barefoot": bool(self.barefoot.get()),
                            "barefoot_morph": (self.foot.get(
                                "barefoot_morph", "") if self.foot else ""),
                            "model": self.cfg.get("last_model", "")
                            if self.ankle_y is not None else "",
                            "ankle_y": round(self.ankle_y, 3)
                            if self.ankle_y else "",
                            "bone_frames": info})
                    except Exception:
                        pass
        lines = []
        for src, dst, info in results:
            if dst:
                lines.append(f"{os.path.basename(src)} -> {os.path.basename(dst)} ({info} bone frames)")
            else:
                lines.append(f"{os.path.basename(src)}: failed — {info}")
        messagebox.showinfo("Batch clean", "\n".join(lines))

    # --- Auto settings: heuristics on the motion curves ---
    def _center(self):
        return self.series["センター"] if self.series else {}

    def auto_end(self):
        c = self._center()
        if not c:
            return
        frames = sorted(c)
        i = len(frames) - 1
        while i > 0 and abs(c[frames[i]] - c[frames[i - 1]]) < 0.02:
            i -= 1
        while i > 0 and c[frames[i]] < c[frames[i - 1]] - 0.02:
            i -= 1
        end = frames[i]
        # walking to the PC is mostly sideways/depth movement, which the
        # height line misses: find where the body leaves the dance area
        # (median spot of the first 60%) and stays gone
        pos = getattr(self, "center_pos", {})
        if pos:
            base = frames[:int(len(frames) * 0.6)] or frames
            xs = sorted(pos[f][0] for f in base if f in pos)
            zs = sorted(pos[f][2] for f in base if f in pos)
            if xs and zs:
                mx, mz = xs[len(xs) // 2], zs[len(zs) // 2]
                dist = {f: ((pos[f][0] - mx) ** 2 + (pos[f][2] - mz) ** 2) ** 0.5
                        for f in frames if f in pos}
                for f in frames:
                    if f < frames[-1] * 0.4:
                        continue
                    window = [dist[g] for g in frames if f <= g < f + 90 and g in dist]
                    if window and sum(v > 8 for v in window) / len(window) > 0.9:
                        end = min(end, max(f - 10, 0))
                        break
        if self._algo() == "precise":
            # activity (center travel + tracked rotation) can
            # run a few frames past the height heuristic's end
            # (sexy__i_think: height 1306, activity to 1315,
            # freeze starts 1315); extend only a short way, so
            # walk-to-PC (gg: activity to 733, departure end
            # 548) is never re-included
            tq = self.series.get("__tracked_quat__", {})
            act = {}
            for f in frames:
                a = 0.0
                if f in pos and f - 1 in pos:
                    a += math.dist(pos[f], pos[f - 1])
                for qf in tq.values():
                    if f in qf and f - 1 in qf:
                        a += 1 - abs(sum(
                            x * y for x, y in zip(qf[f], qf[f - 1])))
                act[f] = a
            active = [f for f in frames
                      if sum(act.get(g, 0.0)
                             for g in range(f, f + 30)) / 30 > 0.01]
            if active and end < max(active) <= end + 45:
                end = max(active)
        try:
            return max(end, self.start.get())
        except Exception:
            return end

    def auto_raise(self, end=None):
        if not self.series:
            return
        end = self.end.get() if end is None else end
        ik_frames = None
        if self._algo() == "precise" and self.src.get():
            try:
                d, n, _, _, _, _ = self._read_src()
                ik_frames = _ik_frames(d, n)
            except Exception:
                ik_frames = None
        return auto_raise_value(
            self.series, self.start.get(), end, self._algo(),
            ik_frames=ik_frames)

    def auto_floor(self):
        if self.foot is not None:
            # clamp at the offset where the sole itself reaches the
            # floor (the old -ankle value let the sole sink a whole
            # ankle-height under it)
            margin = 0.02 if self._algo() == "precise" else 0.05
            value = round(-self.foot["sole_y"] + margin, 2)
        elif self.ankle_y is not None:
            value = round(-self.ankle_y + 0.05, 2)
        else:
            value = 0.3
        return min(max(value, -10.0), 5.0)

    def _confirm_auto(self, changes):
        """changes: list of (label, var, new_value). Show editable values;
        nothing is applied until the user clicks Use these."""
        changes = [(label, var, 0.0 if new == 0 else new)
                   for label, var, new in changes
                   if new is not None
                   and isinstance(new, (int, float))
                   and math.isfinite(new)]
        if not changes:
            messagebox.showinfo("Auto", "No changes suggested; the current values already look right.")
            return
        win = tk.Toplevel(self)
        win.title("Auto settings")
        win.resizable(False, False)
        win.transient(self)
        win.grab_set()
        tk.Label(win, text=self._t("Suggested values. Edit any of them before applying:"),
                 anchor="w").grid(row=0, column=0, columnspan=3, padx=10, pady=8, sticky="w")
        entries = []
        for i, (label, var, new) in enumerate(changes, start=1):
            tk.Label(win, text=self._t(label), anchor="w").grid(row=i, column=0, padx=10, pady=3, sticky="w")
            tk.Label(win, text=f"{var.get()}  →").grid(row=i, column=1, pady=3)
            e = tk.Entry(win, width=9)
            e.insert(0, str(new))
            e.grid(row=i, column=2, padx=10, pady=3)
            entries.append((var, e))
        def apply():
            try:
                values = [type(var.get())(float(e.get()))
                          if isinstance(var.get(), int)
                          else type(var.get())(e.get())
                          for var, e in entries]
            except Exception:
                messagebox.showwarning("Auto settings",
                                       "One value is not a number. Correct it or cancel.",
                                       parent=win)
                return
            if any(not math.isfinite(v) for v in values):
                messagebox.showwarning("Auto settings",
                                       "Values must be finite numbers. Correct it or cancel.",
                                       parent=win)
                return
            for (var, _), value in zip(entries, values):
                var.set(value)
            win.destroy()
            self.draw()
        tk.Button(win, text=self._t("Apply"), command=apply).grid(
            row=len(changes) + 1, column=1, padx=6, pady=10, sticky="ew")
        tk.Button(win, text=self._t("Cancel"), command=win.destroy).grid(
            row=len(changes) + 1, column=2, padx=10, pady=10, sticky="ew")
        win.bind("<Escape>", lambda e: win.destroy())
        win.bind("<Return>", lambda e: apply())
        self._center_dialog(win)
        if entries:
            entries[0][1].focus_set()
            entries[0][1].select_range(0, "end")

    def auto_end_btn(self):
        if self._auto_guard():
            self._confirm_auto(
                [("End frame", self.end, self.auto_end())])

    def auto_raise_btn(self):
        if self._auto_guard():
            self._confirm_auto([("Foot lift", self.raise_by, self.auto_raise())])

    def _auto_kept(self, end):
        removed = set()
        for a, b in self.cuts:
            removed.update(range(max(a, self.start.get()),
                                 min(b, end) + 1))
        if self.remove_frozen.get() and self.series:
            removed.update(frozen_frames(
                self.series, self.start.get(), end,
                center_pos=self.center_pos))
        return [f for f in range(self.start.get(), end + 1)
                if f not in removed]

    def auto_center(self, end=None, raise_by=None, floor=None,
                    smooth=None, thin=None, despike=None):
        end = self.end.get() if end is None else end
        raise_by = self.raise_by.get() if raise_by is None else raise_by
        floor = self.floor.get() if floor is None else floor
        smooth = self.smooth.get() if smooth is None else smooth
        thin = self.thin.get() if thin is None else thin
        despike = self.despike.get() if despike is None else despike
        if self.foot is not None and self.src.get():
            # Optimize the actual planted-sole objective for the
            # values Auto is about to suggest. Computing this from
            # the stale pre-Auto settings (foot lift 4.5, End 900
            # on gg.vmd) found no planted frames and suggested
            # Center lift 0, erasing Ryan's manual -0.66 and
            # leaving ~10% of planted frames hovering.
            try:
                d, n, _, _, _, _ = self._read_src()
                kept = self._auto_kept(end)
                best = optimize_center_lift(
                    d, n, kept, raise_by, floor, smooth=smooth,
                    thin=thin, despike=despike, foot=self.foot,
                    ankle_y=self.ankle_y or 1.0,
                    dynamic=bool(self.dynamic.get()),
                    loop_fade=int(self._num(self.loop_fade, 0))
                    if hasattr(self, "loop_fade") else 0,
                    stabilize=self._num(self.stabilize, 0.0)
                    if hasattr(self, "stabilize") else 0.0,
                    smart_thin=bool(self.smart_thin.get())
                    if hasattr(self, "smart_thin") else False,
                    center_pos=self.center_pos)
                if best is not None:
                    return best[0]
            except Exception:
                pass
        c = self._center()
        vals = sorted(y for f, y in c.items()
                      if self.start.get() <= f <= end
                      and math.isfinite(y))
        if not vals:
            return None
        p5 = vals[len(vals) // 20]  # low point of the dance, ignoring dips
        value = round(min(max(-p5, 0), 5), 1)
        return 0.0 if value == 0 else value

    def auto_center_btn(self):
        if self._auto_guard():
            self._confirm_auto([("Center lift", self.center_lift, self.auto_center())])

    def auto_floor_btn(self):
        if self._auto_guard():
            self._confirm_auto([("Floor level", self.floor, self.auto_floor())])

    def auto_smooth(self, end=None):
        if not self.src.get():
            return None
        try:
            jitter = motion_jitter(
                self.src.get(), self.start.get(),
                self.end.get() if end is None else end)
        except Exception:
            return None
        return auto_smooth_value(jitter, self._algo())

    def auto_thin(self, end=None):
        """Classic/gentle: keyframe density. Precise: measured
        interpolation error over the kept range."""
        if not self.src.get() or not self.series:
            return None
        try:
            st = motion_stats(self.src.get())
        except Exception:
            return None
        density = st["bone_frames"] / max(st["frames"], 1)
        if self._algo() == "precise" and density <= 4:
            return 1  # already sparse; leave it alone
        return auto_thin_value(
            self.series, self.start.get(),
            self.end.get() if end is None else end,
            self._algo(), density=density)

    def auto_despike(self, end=None):
        if not self.src.get():
            return None
        try:
            d, n, _, _, _, _ = self._read_src()
            kept = self._auto_kept(
                self.end.get() if end is None else end)
            spikes = len(despiked_values(d, n, kept, 0.3))
            if self._algo() == "precise" and spikes >= 10:
                return 0.2  # many glitches: catch smaller ones
            if self._algo() == "gentle":
                return 0.5 if spikes >= 3 else 0.0
        except Exception:
            return None
        return 0.3 if spikes >= 3 else 0.0

    def _set_auto_algorithm(self, value):
        self.auto_algorithm.set(value)
        self.cfg["auto_algorithm"] = value
        save_config(self.cfg)

    def _algo(self):
        value = self.auto_algorithm.get() \
            if hasattr(self, "auto_algorithm") else "precise"
        return value if value in AUTO_ALGORITHMS else "precise"

    def _auto_guard(self):
        if not self.src.get():
            messagebox.showinfo(
                "Auto", "Open a motion file first.")
            return False
        return True

    def auto_all(self):
        if not self._auto_guard():
            return
        # Compute every suggestion from the values Auto itself is
        # proposing, in dependency order. The old version evaluated
        # each heuristic against the stale current settings, so
        # Center lift was measured at foot lift 4.5 / End 900 and
        # came back 0 on gg.vmd. Start frame is never touched.
        end = self.auto_end()
        raise_by = self.auto_raise(end)
        floor = self.auto_floor()
        smooth = self.auto_smooth(end)
        thin = self.auto_thin(end)
        despike = self.auto_despike(end)
        center = self.auto_center(
            end=end, raise_by=raise_by, floor=floor,
            smooth=smooth, thin=thin, despike=despike)
        self._confirm_auto([
            ("End frame", self.end, end),
            ("Foot lift", self.raise_by, raise_by),
            ("Floor level", self.floor, floor),
            ("Center lift", self.center_lift, center),
            ("Smoothing", self.smooth, smooth),
            ("Keep every Nth frame", self.thin, thin),
            ("Spike repair", self.despike, despike),
        ])

    def _window(self):
        return self.view if self.view else (0, max(self.last, 1))

    def hover(self, e):
        if not self.series:
            return
        va, vb = self._window()
        W = max(self.canvas.winfo_width(), 200)
        frac = min(max((e.x - 30) / max(W - 45, 1), 0), 1)
        frame = int(va + (vb - va) * frac)
        if frame != self.hover_frame:
            self.hover_frame = frame
            self.draw()

    def graph_cut_click(self, e):
        """Ctrl+click sets the cut start frame from the graph;
        Ctrl+Shift+click sets the cut end frame."""
        if not self.series or self.easy_mode.get():
            return  # cuts are an advanced control, hidden in Easy
        va, vb = self._window()
        W = max(self.canvas.winfo_width(), 200)
        frac = min(max((e.x - 30) / max(W - 45, 1), 0), 1)
        frame = int(round(va + (vb - va) * frac))
        entry = self.cut_b if e.state & 0x0001 else self.cut_a
        entry.delete(0, "end")
        entry.insert(0, str(frame))
        self.hover_frame = frame
        self.draw()
        return "break"

    def zoom(self, e):
        if not self.series:
            return
        a, b = self._window()
        span = b - a
        factor = 0.8 if (getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4) else 1.25
        W = max(self.canvas.winfo_width(), 200)
        frac = min(max((e.x - 30) / max(W - 45, 1), 0), 1)
        center = a + span * frac
        span = min(max(span * factor, 20), max(self.last, 1))
        a = min(max(center - span * frac, 0), max(self.last - span, 0))
        self.view = (a, a + span)
        self.draw()

    def pan(self, e):
        if not self.series or self._drag is None:
            return
        a, b = self._window()
        W = max(self.canvas.winfo_width(), 200)
        df = (self._drag - e.x) / max(W - 45, 1) * (b - a)
        self._drag = e.x
        a = min(max(a + df, 0), max(self.last - (b - a), 0))
        self.view = (a, a + (b - a))
        self.draw()

    def _num(self, var, fallback=0.0):
        """Slider/entry value, or fallback while the entry holds
        half-typed text like "-" (var.get raises TclError then, and
        draw is bound to every keystroke via trace)."""
        try:
            v = var.get()
        except Exception:
            return fallback
        return v if isinstance(v, (int, float)) and math.isfinite(v) else fallback

    def _reach_drop(self, start, end, raise_by, removed):
        """Cached reach deficit for the verdict line."""
        if self.foot is None or not self.src.get():
            return 0.0
        try:
            key = (self.src.get(), os.path.getmtime(self.src.get()),
                   start, end, raise_by, _foot_key(self.foot),
                   tuple(sorted(removed)))
            if getattr(self, "_drop_cache", (None,))[0] == key:
                return self._drop_cache[1]
            d, n, _, _, _, _ = self._read_src()
            kept = [f for f in range(start, end + 1) if f not in removed]
            drop = reach_center_drop(d, n, kept, raise_by,
                                     self.ankle_y or 1.0, self.foot)
            self._drop_cache = (key, drop)
            return drop
        except Exception:
            return 0.0

    def _setting_num(self, name, fallback=0.0):
        var = getattr(self, name, None)
        return self._num(var, fallback) if var is not None else fallback

    def _verdict_sole_stats(self, start, end, raise_by, floor,
                            removed):
        """Planted-sole simulation for the verdict line, cached.
        The context (foot-lock, reach, emitted poses) is rebuilt
        only when a setting it depends on changes; Center lift is
        scored from the cached samples, so dragging it is cheap.
        Returns None without model geometry / planted frames, in
        which case the verdict falls back to the IK-offset count."""
        if self.foot is None or not self.src.get():
            return None
        try:
            smooth = int(self._setting_num("smooth", 0))
            thin = int(self._setting_num("thin", 1))
            despike = self._setting_num("despike", 0.0)
            loop_fade = int(self._setting_num("loop_fade", 0))
            stabilize = self._setting_num("stabilize", 0.0)
            smart = bool(self.smart_thin.get()) \
                if hasattr(self, "smart_thin") else False
            key = (self.src.get(), os.path.getmtime(self.src.get()),
                   start, end, raise_by, floor, smooth, thin,
                   despike, loop_fade, stabilize, smart,
                   bool(self.dynamic.get()), _foot_key(self.foot),
                   tuple(sorted(removed)))
            cached_key, ctx = getattr(
                self, "_sole_ctx_cache", (None, None))
            if cached_key != key:
                d, n, _, _, _, _ = self._read_src()
                kept = [f for f in range(start, end + 1)
                        if f not in removed]
                ctx = _sole_context(
                    d, n, kept, raise_by, floor, smooth, thin,
                    despike, self.foot, self.ankle_y or 1.0,
                    bool(self.dynamic.get()), loop_fade=loop_fade,
                    stabilize=stabilize, smart_thin=smart,
                    center_pos=self.center_pos)
                self._sole_ctx_cache = (key, ctx)
            if ctx is None:
                return None
            return _sole_stats(
                ctx, self._setting_num("center_lift", 0.0))
        except Exception:
            return None

    def _read_src(self):
        """Parsed source motion, cached by path+mtime+size.
        Verdict/Auto/preview each re-read and re-parsed the
        whole VMD on every settings change."""
        path = self.src.get()
        key = (path, os.path.getmtime(path), os.path.getsize(path))
        if getattr(self, "_src_cache", (None, None))[0] != key:
            self._src_cache = (key, read_vmd(path))
        return self._src_cache[1]

    def draw(self, immediate=False):
        """Coalesce redraws: slider traces fire per tick, and a
        full draw (graph + verdict simulation) per tick made
        the UI feel sluggish as features accumulated. Traces
        schedule one draw 50ms out; direct actions that must
        paint now pass immediate=True."""
        if immediate:
            if getattr(self, "_draw_job", None) is not None:
                self.after_cancel(self._draw_job)
                self._draw_job = None
            self._draw_now()
            return
        if getattr(self, "_draw_job", None) is None:
            self._draw_job = self.after(50, self._draw_scheduled)

    def _draw_scheduled(self):
        self._draw_job = None
        self._draw_now()

    def _draw_now(self):
        c = self.canvas
        c.delete("all")
        W, H = max(self.canvas.winfo_width(), 200), max(self.canvas.winfo_height(), 150)
        if not self.series:
            c.create_text(W // 2, H // 2, fill="#8fa3b0",
                          text=self._t("No motion loaded"))
            if hasattr(self, "easy_verdict"):
                self.easy_verdict.config(
                    text=self._t("Open a motion file to begin."))
                self.easy_status.config(text="")
            return
        last = max(self.last, 1)
        va, vb = self._window()
        start, end = int(self._num(self.start, 0)), int(self._num(self.end, self.last))
        raise_by, floor = self._num(self.raise_by), self._num(self.floor)
        # y scale: -8..16 units
        def X(f):
            return 30 + (W - 45) * (f - va) / max(vb - va, 1)
        def Y(v):
            return H - 25 - (H - 45) * (v + 8) / 24
        # trimmed-away regions
        c.create_rectangle(X(0), 10, X(min(start, last)), H - 25, fill="#2a1418", outline="")
        c.create_rectangle(X(max(end, 0)), 10, X(last), H - 25, fill="#2a1418", outline="")
        # frames that will not be in the output: cut sections plus
        # frozen sections. The verdict, contact markers, foot-lock
        # preview, and status estimate must all ignore them, or the
        # preview disagrees with what Save writes.
        removed = set()
        for a, b in self.cuts:
            removed.update(range(max(a, start),
                                 min(b, end, self.last) + 1))
        frozen_count = 0
        if self.remove_frozen.get():
            fr = sorted(frozen_frames(self.series, start, end, center_pos=self.center_pos))
            frozen_count = len([f for f in fr if f not in removed])
            removed.update(fr)
            if fr:
                run_start = prev = fr[0]
                for f in fr[1:] + [None]:
                    if f is None or f > prev + 1:
                        c.create_rectangle(X(run_start), 10, X(prev), H - 25,
                                           fill="#3a2a10", outline="")
                        run_start = f
                    prev = f if f is not None else prev
        for a, b in self.cuts:
            c.create_rectangle(X(a), 10, X(b), H - 25, fill="#3a1030", outline="")
            c.create_text((X(a) + X(b)) / 2, 22, fill="#ff9ecf", text=self._t("cut"))
        if self.auto_end_mark is not None and va <= self.auto_end_mark <= vb:
            mx = X(self.auto_end_mark)
            c.create_line(mx, 10, mx, H - 25, fill="#ffd479", dash=(2, 3))
            c.create_text(mx, H - 38, fill="#ffd479", anchor="center",
                          text=f"{self._t('Auto end')}: {self.auto_end_mark}")
        if self.hover_frame is not None and va <= self.hover_frame <= vb:
            hx = X(self.hover_frame)
            c.create_line(hx, 10, hx, H - 25, fill="#5a6b76")
            c.create_text(hx + 4, 18, fill="#c9d6de", anchor="w",
                          text=str(self.hover_frame))
        # height gridlines with unit labels
        for gv in (-5, 5, 10, 15):
            c.create_line(30, Y(gv), W - 15, Y(gv), fill="#22303a")
            c.create_text(27, Y(gv), anchor="e", fill="#5a6b76",
                          text=str(gv), font=("TkDefaultFont", 8))
        c.create_text(27, Y(0), anchor="e", fill="#39c5bb", text="0",
                      font=("TkDefaultFont", 8))
        # floor line at y=0 and clamp line
        c.create_line(30, Y(0), W - 15, Y(0), fill="#39c5bb", width=2)
        c.create_text(W - 18, Y(0) - 8, anchor="e", fill="#39c5bb", text=self._t("Floor"))
        c.create_line(30, Y(floor), W - 15, Y(floor), fill="#ffb86b", dash=(4, 3))
        c.create_text(W - 18, Y(floor) + 10, anchor="e", fill="#ffb86b", text=self._t("Floor level"))
        # Legend (Ryan: in-app explanation was too vague).
        legend = (("#e8f6f5", self._t("Center height")),
                  ("#ffb86b", self._t("Left foot")),
                  ("#6cb6ff", self._t("Right foot")),
                  ("#39c5bb", self._t("Floor")),
                  ("#3a2a10", self._t("Frozen")),
                  ("#ff9ecf", self._t("Cut")))
        lx = W - 150
        c.create_rectangle(lx - 8, 12, W - 12, 12 + 15 * len(legend) + 6,
                           fill="#0b1116", outline="#22303a")
        for i, (color, label) in enumerate(legend):
            yy = 22 + 15 * i
            c.create_line(lx, yy, lx + 18, yy, fill=color, width=3)
            c.create_text(lx + 24, yy, anchor="w", fill="#c9d6de",
                          text=label, font=("TkDefaultFont", 8))
        # center height (white) - flat stretch = freeze, dive = walk to PC
        pts = []
        for f in sorted(self.series["センター"]):
            v = self.series["センター"][f]
            if math.isfinite(v):
                pts += [X(f), Y(v)]
        if len(pts) > 3:
            c.create_line(*pts, fill="#e8f6f5", width=1)
        c.create_text(34, 18, anchor="w", fill="#e8f6f5", text=self._t("Center height"))
        # leg IK after raise+clamp (orange/blue). The sole is through
        # the floor when the IK offset drops below -sole_y (sole
        # height = offset + sole_y at rest pitch).
        clip = 0
        nonfinite = 0
        ankle = self.ankle_y or 1.0
        ik_floor = _dynamic_ik_floor(floor, self.foot) \
            if self.dynamic.get() else floor
        adj, proc_y = {}, {}
        if self.dynamic.get() and self.src.get():
            try:
                smooth = int(self._setting_num("smooth", 0))
                despike = self._setting_num("despike", 0.0)
                loop_fade = int(self._setting_num("loop_fade", 0))
                key = (self.src.get(),
                       os.path.getmtime(self.src.get()),
                       start, end, raise_by, ankle, _foot_key(self.foot),
                       tuple(self.cuts), self.remove_frozen.get(),
                       smooth, despike, loop_fade, floor)
                if self._adj_cache[0] == key:
                    adj, proc_y = self._adj_cache[1]
                else:
                    d, n, _, _, _, _ = self._read_src()
                    kept = [f for f in range(start, end + 1)
                            if f not in removed]
                    processed = _processed_poses(
                        smoothed_values(d, n, kept, smooth)
                        if smooth else {},
                        despiked_values(d, n, kept, despike)
                        if despike else {},
                        _loop_blend_values(d, n, kept, loop_fade)
                        if loop_fade else {})
                    adj = foot_lock_adjustments(
                        d, n, kept, raise_by, ankle, self.foot,
                        processed=processed, ik_floor=ik_floor)
                    proc_y = {k: v[0][1] for k, v in
                              processed.items()
                              if k[0] in ("左足ＩＫ", "右足ＩＫ")}
                    self._adj_cache = (key, (adj, proc_y))
            except Exception:
                adj, proc_y = {}, {}
        for name, color in (("左足ＩＫ", "#ffb86b"), ("右足ＩＫ", "#6cb6ff")):
            pts = []
            for f in sorted(self.series[name]):
                if start <= f <= end and not math.isfinite(self.series[name][f]):
                    if f not in removed:
                        nonfinite += 1
                if start <= f <= end and math.isfinite(self.series[name][f]):
                    base_y = proc_y.get((name, f),
                                        self.series[name][f])
                    v = max(base_y + raise_by
                            + adj.get((name, f), 0.0), ik_floor)
                    # Without a model there is no sole reference,
                    # so under-floor cannot be judged at all
                    # (Ryan, 2026-12-28): do not count clip
                    # against an assumed sole_y of 0.
                    if self.foot and v < -self.foot["sole_y"] - 0.02 \
                            and f not in removed:
                        clip += 1
                    pts += [X(f), Y(v)]
            if len(pts) > 3:
                c.create_line(*pts, fill=color, width=1)
        if self.contact_marks.get():
            spans = contact_spans(self.series, start, end, raise_by,
                                  ik_floor, exclude=removed)
            for name, color, yy in (("左足ＩＫ", "#ffb86b", H - 32),
                                    ("右足ＩＫ", "#6cb6ff", H - 28)):
                for a, b in spans[name]:
                    c.create_line(X(a), yy, max(X(b), X(a) + 2), yy,
                                  fill=color, width=3)
        c.create_text(34, 34, anchor="w", fill="#ffb86b", text=self._t("Left foot"))
        c.create_text(84, 34, anchor="w", fill="#6cb6ff", text=self._t("Right foot"))
        if self.cfg.get("lang") == "ja":
            axis = f"フレーム {int(va)}  ·  スクロールでズーム、ドラッグで移動、ダブルクリックでリセット"
            axis_end = f"フレーム {int(vb)}"
        else:
            axis = f"Frame {int(va)}  ·  scroll to zoom, drag to pan, double-click to reset"
            axis_end = f"Frame {int(vb)}"
        c.create_text(30, H - 10, anchor="w", fill="#8fa3b0", text=axis)
        c.create_text(W - 15, H - 10, anchor="e", fill="#8fa3b0", text=axis_end)

        if self.guide.get():
            g = "#ffd479"
            c.create_text(X(last*0.18), Y(13), fill=g, anchor="center",
                          text=self._t("Flat center line: frozen or getting ready.\nTrim it with Start frame."))
            c.create_text(X(last*0.55), Y(13), fill=g, anchor="center",
                          text=self._t("Moving lines: the performance."))
            c.create_text(X(last*0.88), Y(13), fill=g, anchor="center",
                          text=self._t("Center line drops: walking back to the PC.\nTrim it with End frame."))
            c.create_text(X(last*0.5), Y(-6.5), fill=g, anchor="center",
                          text=self._t("Orange and blue lines are the feet. Below the teal line is under the floor.\n"
                               "Foot lift raises the feet; floor level limits how far they sink.\n"
                               "Shaded sections are removed when saving."))
        if hasattr(self, "status"):
            cut_frames = sum(max(0, min(b, end) - max(a, start) + 1)
                             for a, b in self.cuts)
            kept_frames = max(end - start + 1 - cut_frames - frozen_count, 0)
            speed = self._num(self.speed, 1.0) or 1.0
            out_frames = round(kept_frames / speed) if kept_frames else 0
            if self.cfg.get("lang") == "ja":
                status_text = (f"出力: 約 {out_frames} フレーム "
                               f"(30fpsで {out_frames / 30:.1f} 秒)、"
                               f"カット {cut_frames}、静止削除 {frozen_count} "
                               f"({100.0 * frozen_count / max(end - start + 1, 1):.0f}%)")
            else:
                status_text = (f"Output: about {out_frames} frames "
                               f"({out_frames / 30:.1f} seconds at 30 fps), "
                               f"{cut_frames} cut, {frozen_count} frozen removed "
                               f"({100.0 * frozen_count / max(end - start + 1, 1):.0f}%)")
            # Frozen-removal count gets the same severity scaling:
            # a few frozen frames is a neutral note, most of the
            # motion frozen is worth flagging.
            frozen_sev = count_severity(
                frozen_count, max(end - start + 1, 1)) \
                if self.remove_frozen.get() else 0
            status_fg = SEVERITY_COLORS[frozen_sev] \
                if frozen_sev >= 2 else ("#aaaaaa" if self.theme.get() != "light" else "#555")
            self.status.config(text=status_text, fg=status_fg)
            if hasattr(self, "easy_status"):
                self.easy_status.config(text=status_text, fg=status_fg)
        # Verdict: every warning carries a severity (percent of
        # kept frames, or hover distance), and the most
        # severe one wins the line. 35 frames under the floor in a
        # long motion is a green "barely anything" note, not red.
        ja = self.cfg.get("lang") == "ja"
        kept_total = max(end - start + 1 - len(
            [f for f in removed if start <= f <= end]), 1)
        candidates = []  # (severity, tiebreak, text)
        if end < start:
            candidates.append((3, 9,
                "終了フレームが開始フレームより前です。" if ja else
                "End frame is before Start frame — nothing to save."))
        if nonfinite:
            sev = count_severity(nonfinite, kept_total)
            pct = 100.0 * nonfinite / max(kept_total, 1)
            if ja:
                text = (f"足データが壊れているフレームが少しあります ({nonfinite}、{pct:.0f}%)。保存時に修正されます。" if sev == 1 else
                        f"{nonfinite} フレーム ({pct:.0f}%) の足データが壊れています (NaN/無限大)。保存時に修正されます。")
            else:
                text = (f"A few foot frames have broken data ({nonfinite}, {pct:.0f}%) — barely anything, repaired on save." if sev == 1 else
                        f"{'Some' if sev == 2 else 'Many'} foot frames have broken data ({nonfinite}, {pct:.0f}%, NaN/infinity) — they are repaired on save.")
            candidates.append((sev, 3, text))
        # With a model loaded the verdict comes from the planted
        # sole simulation (pitch, reach, Center lift, and the
        # foot-lock internal drop all accounted), as under/hover
        # percents of planted frames with the same severity bands.
        # Counting clamped IK offsets against -sole_y was blind:
        # with Auto floor/foot-lock the clamp sits at that line,
        # so it read ~0 while a quarter of planted soles were
        # under the floor, and the hover warning ignored Center
        # lift and foot-lock entirely.
        sole_stats = self._verdict_sole_stats(
            start, end, raise_by, floor, removed)
        if sole_stats is not None:
            dynamic = bool(self.dynamic.get())
            under_pct = sole_stats["under_pct"]
            if pct_severity(under_pct):
                sev = pct_severity(under_pct)
                if ja:
                    text = (f"接地した足裏が少し床下に沈みます (接地フレームの{under_pct:.0f}%) — ほとんど問題ありません。" if sev == 1 else
                            f"接地した足裏の{under_pct:.0f}%が床下にあります — " +
                            ("接地した足裏はIKで固定されるためセンター補正では上がりません。裸足設定・モデル・平滑化/間引きを確認してください。" if dynamic else
                             "足の高さ補正か床レベルを上げてください。"))
                else:
                    text = (f"A few planted soles dip under the floor ({under_pct:.0f}% of planted frames) — barely anything." if sev == 1 else
                            f"{'Some' if sev == 2 else 'Many'} planted soles are under the floor ({under_pct:.0f}% of planted frames) — " +
                            ("planted soles are pinned by the IK target, so Center lift will not raise them — check Barefoot/model match, or reduce smoothing/thinning." if dynamic else
                             "increase foot lift or floor level."))
                candidates.append((sev, 1, text))
            hover_pct = sole_stats["hover_pct"]
            if pct_severity(hover_pct):
                sev = pct_severity(hover_pct)
                median = sole_stats["median"]
                if ja:
                    text = (f"接地した足裏が少し浮きます ({hover_pct:.0f}%、中央値 {median:+.2f}) — ほとんど問題ありません。" if sev == 1 else
                            f"接地した足裏の{hover_pct:.0f}%が床から浮きます (中央値 {median:+.2f}) — " +
                            ("センター補正を下げるか、センター補正の自動を使ってください。" if dynamic else
                             "動的フットロックかセンター補正の自動を使ってください。"))
                else:
                    text = (f"A few planted soles hover above the floor ({hover_pct:.0f}%, median {median:+.2f}) — barely anything." if sev == 1 else
                            f"{'Some' if sev == 2 else 'Many'} planted soles hover above the floor ({hover_pct:.0f}%, median {median:+.2f}) — " +
                            ("lower Center lift or use Auto center lift." if dynamic else
                             "turn on dynamic foot-lock or use Auto center lift."))
                candidates.append((sev, 2, text))
            # Cap-bound residual: foot-lock iteration could not
            # plant these frames (isolated glitch kept under the
            # correction cap, or a section too deep to converge).
            # Warn with the same percent severity instead of the
            # old silent under-floor section.
            cap_count, cap_total, cap_worst = sole_stats.get(
                "cap_bound", (0, 0, 0.0))
            if dynamic and cap_count and cap_total:
                cap_pct = 100.0 * cap_count / cap_total
                sev = pct_severity(cap_pct)
                if sev:
                    if ja:
                        text = (f"フットロックの補正上限に達した接地フレームが少しあります ({cap_count}、{cap_pct:.0f}%、最大 {cap_worst:.2f}) — ほとんど問題ありません。" if sev == 1 else
                                f"フットロックの補正上限に達した接地フレームがあります ({cap_count}、{cap_pct:.0f}%、最大 {cap_worst:.2f}) — その足裏は床からずれる可能性があります。深い区間やグリッチを確認してください。")
                    else:
                        text = (f"A few planted frames hit the foot-lock correction limit ({cap_count}, {cap_pct:.0f}%, worst {cap_worst:.2f}) — barely anything." if sev == 1 else
                                f"{'Some' if sev == 2 else 'Many'} planted frames hit the foot-lock correction limit ({cap_count}, {cap_pct:.0f}%, worst {cap_worst:.2f}) — those soles may sit off the floor; check for a deep or glitchy section.")
                    candidates.append((sev, 0, text))
        else:
            if self.foot is None:
                # No model = no sole/ankle reference, so the
                # verdict must not claim feet are fine. It
                # calculates as soon as a model and motion are
                # both loaded (draw runs on either load).
                candidates.append((0, 8,
                    "モデルを読み込むと、足が床下に沈むか判定できます。" if ja else
                    "Load a model to check feet against the floor — without one there is no sole to measure from."))
            drop = 0.0 if self.dynamic.get() else \
                self._reach_drop(start, end, raise_by, removed)
            # Account for Center lift even without simulation
            # geometry: lowering the body by the deficit plants it.
            if drop:
                drop = max(0.0, drop + min(
                    self._setting_num("center_lift", 0.0), 0.0))
            if hover_severity(drop):
                sev = hover_severity(drop)
                if ja:
                    text = (f"体が少し高く、足が約{drop:.1f}浮きます — 動的フットロックかセンター補正の自動で直ります。" if sev == 1 else
                            f"体が高すぎて足が床に届きません (約{drop:.1f}浮きます) — 動的フットロックかセンター補正の自動を使ってください。")
                else:
                    text = (f"The body sits slightly high (feet hover about {drop:.1f}) — dynamic foot-lock or Auto center lift clears it." if sev == 1 else
                            f"The body sits too high for the legs to reach the floor (feet hover about {drop:.1f}) — turn on dynamic foot-lock or use Auto center lift.")
                candidates.append((sev, 2, text))
            if clip:
                sev = count_severity(clip, kept_total)
                pct = 100.0 * clip / max(kept_total, 1)
                if ja:
                    text = (f"床下に少し沈む足があります ({clip} フレーム、{pct:.0f}%) — ほとんど問題ありません。" if sev == 1 else
                            f"{clip} フレーム ({pct:.0f}%) の足が床下にあります — 足の高さ補正か床レベルを上げてください。")
                else:
                    text = (f"Only {clip} foot frames dip under the floor ({pct:.0f}%) — barely anything; a touch more foot lift or floor level clears it." if sev == 1 else
                            f"{'Some' if sev == 2 else 'Many'} foot frames are under the floor ({clip}, {pct:.0f}%) — increase foot lift or floor level.")
                candidates.append((sev, 1, text))
        if candidates:
            sev, _, verdict_text = max(candidates)
            if sole_stats is not None and bool(self.dynamic.get()):
                # Show the net body offset so Center lift moves
                # are always visible, even when the under/hover
                # percent itself is pinned by the IK target.
                net = sole_stats["total_center"]
                drop = sole_stats["needed"]
                verdict_text += (
                    f" (体全体の補正 {net:+.2f}: センター補正 + フットロックの落下 -{drop:.2f})"
                    if ja else
                    f" (net body offset {net:+.2f}: Center lift plus foot-lock drop -{drop:.2f})")
            fg = SEVERITY_COLORS[sev]
        else:
            verdict_text = "床下に沈む足はありません。" if ja else "No feet under the floor."
            fg = SEVERITY_COLORS[0]
        self.verdict.config(text=verdict_text, fg=fg)
        if hasattr(self, "easy_verdict"):
            self.easy_verdict.config(text=verdict_text, fg=fg)
        if hasattr(self, "pinned_verdict"):
            self.pinned_verdict.config(text=verdict_text, fg=fg)


def selftest():
    """Synthetic end-to-end check: build a tiny motion, clean it,
    mirror it twice, append it, and verify every result re-parses."""
    import tempfile
    def record(name, frame, x=0.0, y=0.0, z=0.0):
        rec = bytearray(111)
        enc = name.encode("shift_jis")[:15]
        rec[:len(enc)] = enc
        struct.pack_into("<I", rec, 15, frame)
        struct.pack_into("<3f", rec, 19, x, y, z)
        struct.pack_into("<4f", rec, 31, 0, 0, 0, 1)
        rec[47:111] = bytes([20, 20, 107, 107]) * 16
        return bytes(rec)
    recs = []
    for f in range(61):
        recs.append(record("センター", f, y=0.0))
        recs.append(record("左足ＩＫ", f, x=-1, y=-2.0))
        recs.append(record("右足ＩＫ", f, x=1, y=-2.0))
    header = b"Vocaloid Motion Data 0002" + b"\0" * 5 + b"test" + b"\0" * 16
    tail = struct.pack("<5I", 0, 0, 0, 0, 0)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.vmd")
        with open(src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(recs)))
            for r in recs:
                fh.write(r)
            fh.write(tail)
        out = os.path.join(tmp, "out.vmd")
        n = fix(src, out, 0, 60, 2.0, -0.95, dynamic=True, ankle_y=1.0)
        _, cnt, _, series, last, _ = read_vmd(out)
        assert cnt == n and last == 60, (cnt, n, last)
        ik = [y for name in ("左足ＩＫ", "右足ＩＫ") for y in series[name].values()]
        assert all(abs(y) < 0.01 for y in ik), ik[:3]
        m1, m2 = os.path.join(tmp, "m1.vmd"), os.path.join(tmp, "m2.vmd")
        fix(src, m1, 0, 60, 0, -5, mirror=True)
        fix(m1, m2, 0, 60, 0, -5, mirror=True)
        a, b = open(m2, "rb").read(), open(src, "rb").read()
        assert a[50:54 + len(recs) * 111] == b[50:54 + len(recs) * 111]
        app = os.path.join(tmp, "app.vmd")
        append_motion(src, src, app)
        _, cnt, _, _, last, _ = read_vmd(app)
        assert last == 121, last
        st = motion_stats(src)
        assert st["frames"] == 61 and st["bones"] == 3, st
        # tail sections: morph at frame 50 and an IK display record
        # must follow a trim (regression: IK records are 21 bytes each)
        morph = bytearray(23)
        morph[:4] = b"test"
        struct.pack_into("<I", morph, 15, 50)
        ik_rec = struct.pack("<IBI", 0, 1, 1) + b"IK" + b"\0" * 18 + b"\1"
        tail2 = (struct.pack("<I", 1) + bytes(morph)
                 + struct.pack("<3I", 0, 0, 0)
                 + struct.pack("<I", 1) + ik_rec)
        src2 = os.path.join(tmp, "tail.vmd")
        with open(src2, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(recs)))
            for r in recs:
                fh.write(r)
            fh.write(tail2)
        out2 = os.path.join(tmp, "tail_out.vmd")
        fix(src2, out2, 10, 60, 0, -5)
        d2, _, off2, _, last2, _ = read_vmd(out2)
        morph_frame, = struct.unpack_from("<I", d2, off2 + 4 + 15)
        assert last2 == 50 and morph_frame == 40, (last2, morph_frame)
        sections = split_tail(d2[off2:])
        assert sections is not None and len(sections[4]) == 1, sections
        # regression cases from the v1.60.x bug hunt
        def expect_error(fn, label):
            try:
                fn()
            except ValueError:
                return
            raise AssertionError(f"expected ValueError: {label}")
        expect_error(lambda: fix(src, out, 0, 60, 0, -5, smooth=-1), "smooth -1")
        expect_error(lambda: fix(src, out, 0, 60, float("nan"), -5), "NaN lift")
        expect_error(lambda: fix(src, out, 0, 60, 0, -5, speed=0), "speed 0")
        expect_error(lambda: fix(src, out, 0, 10_000_000, 0, -5), "huge range")
        expect_error(lambda: parse_cuts("-5-10"), "negative cut")
        # morph-only motion keeps its tail and reports its last frame
        morph_only = os.path.join(tmp, "morph_only.vmd")
        with open(morph_only, "wb") as fh:
            fh.write(header[:50]); fh.write(struct.pack("<I", 0))
            fh.write(struct.pack("<I", 1) + bytes(morph)
                     + struct.pack("<4I", 0, 0, 0, 0))
        assert read_vmd(morph_only)[4] == 50
        fix(morph_only, out, 0, 50, 0, -5)
        assert len(split_tail(read_vmd(out)[0][read_vmd(out)[2]:])[0]) == 1
        # thinning must not delete a lone bone
        hair = record("髪", 1, y=3)
        thin_src = os.path.join(tmp, "thin.vmd")
        with open(thin_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(recs) + 1))
            for r in recs:
                fh.write(r)
            fh.write(hair); fh.write(tail)
        fix(thin_src, out, 0, 60, 0, -5, thin=3)
        d3, cnt3, _, _, _, _ = read_vmd(out)
        names = {d3[54 + i * 111:54 + i * 111 + 15].split(b"\0")[0]
                 .decode("shift_jis", "replace") for i in range(cnt3)}
        assert "髪" in names, names
        # NaN data is sanitized, never written back out
        nan_recs = [record("センター", f, y=float("nan") if f == 30 else 0.0)
                    for f in range(61)]
        nan_src = os.path.join(tmp, "nan.vmd")
        with open(nan_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(nan_recs)))
            for r in nan_recs:
                fh.write(r)
            fh.write(tail)
        fix(nan_src, out, 0, 60, 0, -5, smooth=2)
        d4, cnt4, _, _, _, _ = read_vmd(out)
        for i in range(cnt4):
            vals = struct.unpack_from("<7f", d4, 54 + i * 111 + 19)
            assert all(math.isfinite(v) for v in vals), vals
        # append after empty file has no phantom frame
        empty = os.path.join(tmp, "empty.vmd")
        with open(empty, "wb") as fh:
            fh.write(header[:50]); fh.write(struct.pack("<I", 0)); fh.write(tail)
        append_motion(empty, src, app)
        assert read_vmd(app)[4] == 60, read_vmd(app)[4]
        # foot-lock accounts for pitch and sole geometry: a toe-down
        # planted foot needs its ankle above rest height, or the toe
        # digs through the floor (the old offset-0 target did)
        foot = {"ankle_y": 1.0, "sole_y": 0.04, "heel_dz": 0.33,
                "toe_dz": -1.89, "reach": 9.32,
                "chains": {"左": [("センター", (0, 8, 0), None, 0, False),
                                  ("左足", (1, 10.3, 0), None, 0, False)],
                           "右": [("センター", (0, 8, 0), None, 0, False),
                                  ("右足", (-1, 10.3, 0), None, 0, False)]},
                "ik_rest": {"左": (1, 1.0, 0), "右": (-1, 1.0, 0)}}
        toe_down = (math.sin(math.radians(-4)), 0, 0,
                    math.cos(math.radians(-4)))  # about -8 degrees
        dy = _sole_contact_dy(toe_down, foot)
        assert dy < -1.1, dy  # toe sole well below ankle rest drop
        toe_off = (math.sin(math.radians(-15)), 0, 0,
                   math.cos(math.radians(-15)))  # about -30 degrees
        heel = _quat_rotate(toe_off, (0, -0.96, 0.33))[1]
        assert _sole_contact_dy(toe_off, foot) < heel - 0.45
        # reach: body 2 units too high -> foot-lock drops the center
        high_recs = []
        for f in range(61):
            high_recs.append(record("センター", f, y=2.0))
            high_recs.append(record("左足ＩＫ", f, x=0, y=-1.0))
            high_recs.append(record("右足ＩＫ", f, x=0, y=-1.0))
        high_src = os.path.join(tmp, "high.vmd")
        with open(high_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(high_recs)))
            for r in high_recs:
                fh.write(r)
            fh.write(tail)
        d5, n5, _, _, _, _ = read_vmd(high_src)
        drop = reach_center_drop(d5, n5, list(range(61)), 1.0, 1.0, foot)
        assert drop > 1.0, drop
        fix(high_src, out, 0, 60, 1.0, -0.95, dynamic=True,
            ankle_y=1.0, foot=foot)
        _, _, _, _, _, center_pos = read_vmd(out)
        assert center_pos[30][1] < 2.0 - 1.0, center_pos[30]
        # config sanitization
        cfg = _sanitize_config({"presets": [], "width": "wide",
                                "recent": {"a": 1}, "raise": "high"})
        assert cfg["presets"] == {} and cfg["width"] == DEFAULTS["width"]
        assert cfg["recent"] == [] and cfg["raise"] == DEFAULTS["raise"]
        # factory defaults: zero adjustments, neutral 1s stay 1
        fresh = _sanitize_config({})
        assert fresh["raise"] == 0.0 and fresh["floor"] == 0.0
        assert fresh["smooth"] == 0 and fresh["center_lift"] == 0.0
        assert fresh["thin"] == 1 and fresh["barefoot"] is False
        assert _sanitize_config({"barefoot": True})["barefoot"] is True
        assert fresh["write_note"] is True
        assert _sanitize_config({"write_note": False})["write_note"] is False
        assert _sanitize_config({"write_note": "no"})["write_note"] is True
        assert _clean_preset({"barefoot": True}) == {"barefoot": True}
        # preset/config ranges align with the sliders, clamped
        # consistently instead of snapping in the scale widget
        clamped = _clean_preset({"smooth": 30, "thin": 1000,
                                 "raise": 99, "floor": -99,
                                 "center_lift": 99, "speed": 99,
                                 "loop_fade": 99999, "despike": 9})
        assert clamped == {"smooth": 4, "thin": 10, "raise": 10,
                           "floor": -10, "center_lift": 5,
                           "speed": 2.0, "loop_fade": 90,
                           "despike": 1}, clamped
        cfg = _sanitize_config({"smooth": 30, "thin": 1000,
                                "raise": 1.25, "floor": -0.35,
                                "center_lift": 0.35})
        assert cfg["smooth"] == 4 and cfg["thin"] == 10
        assert cfg["raise"] == 1.25 and cfg["floor"] == -0.35
        assert cfg["center_lift"] == 0.35
        assert _sanitize_config({"dismissed_popups": {
            "barefoot_guidance": True, "junk": "yes"}})[
            "dismissed_popups"] == {"barefoot_guidance": True}
        assert _sanitize_config({})["dismissed_popups"] == {}
        # barefoot morph picking: group shoes-off wins, stockings
        # never count, separate height morph is the companion
        fake = [("靴下消し", "Stockings off", 4, 8, []),
                ("ブーツ消し", "Boots off", 4, 0, [(3, 1.0)]),
                ("靴のない高さ", "Barefoot height", 4, 2, []),
                ("_素足V", "_Barefoot V", 0, 1, [])]
        assert _barefoot_morphs(fake) == (1, 2)
        assert _barefoot_morphs(fake[:1]) == (None, None)
        # synthetic PMX: shoe sole at y=0, bare foot at y=0.4,
        # Shoesoff hides the shoe material and drops the root
        # 0.35, so barefoot sole measures 0.4 - 0.35 = 0.05
        def pmx_bytes(with_morphs):
            out = bytearray(b"PMX ")
            out += struct.pack("<f", 2.0)
            out += bytes([8, 0, 0, 2, 1, 1, 2, 1, 1])
            def text(t):
                raw = t.encode("utf-16-le")
                return struct.pack("<i", len(raw)) + raw
            for t in ("Test", "Test", "", ""):
                out += text(t)
            verts = []
            for sx in (1.0, -1.0):  # shoe sole, then bare foot
                verts += [(sx, 0.0, 0.3), (sx, 0.0, -1.5),
                          (sx, 0.1, -0.5)]
                verts += [(sx, 0.4, 0.25), (sx, 0.4, -1.3),
                          (sx, 0.6, -0.5)]
            out += struct.pack("<i", len(verts))
            for v in verts:
                out += struct.pack("<3f3f2f", *v, 0, 1, 0, 0, 0)
                out += bytes([0]) + struct.pack("<h", 0)
                out += struct.pack("<f", 1.0)
            faces = [0, 1, 2, 6, 7, 8, 3, 4, 5, 9, 10, 11]
            out += struct.pack("<i", len(faces))
            for f in faces:
                out += struct.pack("<H", f) if False else \
                    struct.pack("<h", f)
            out += struct.pack("<i", 0)  # textures
            out += struct.pack("<i", 2)  # materials: shoes, body
            for name in ("Shoes", "Body"):
                out += text(name) + text(name)
                out += struct.pack("<4f3ff3f", 1, 1, 1, 1,
                                   0, 0, 0, 1, 0, 0, 0)
                out += bytes([0])  # draw flags
                out += struct.pack("<4ff", 0, 0, 0, 1, 1.0)
                out += struct.pack("<bb", -1, -1)  # textures
                out += bytes([0, 1, 0])  # sphere mode, toon shared
                out += text("") + struct.pack("<i", 6)
            bones = [("全ての親", (0, 0, 0), -1),
                     ("センター", (0, 8, 0), 0)]
            for side, sx in (("左", 1.0), ("右", -1.0)):
                bones += [(side + "足", (sx, 10, 0), 1),
                          (side + "ひざ", (sx, 5, 0), 2),
                          (side + "足首", (sx, 1, 0), 3),
                          (side + "つま先", (sx, 0.5, -1.5), 4),
                          (side + "足ＩＫ", (sx, 1, 0), 0)]
            out += struct.pack("<i", len(bones))
            for name, pos, parent in bones:
                out += text(name) + text(name)
                out += struct.pack("<3f", *pos)
                out += struct.pack("<h", parent)
                out += struct.pack("<iH", 0, 0)
                out += struct.pack("<3f", 0, 0, 0)
            morphs = []
            if with_morphs:
                morphs = [
                    ("Shoesoff", "Shoesoff", 4, 0,
                     [(1, 1.0), (2, 1.0)]),
                    ("靴off", "Shoes off", 0, 8,
                     [(0, 0, (1, 1, 1, 0) + (0,) * 24)]),
                    ("位置調整", "Position", 0, 2,
                     [(0, (0, -0.35, 0), (0, 0, 0, 1))])]
            out += struct.pack("<i", len(morphs))
            for jp, en, panel, mtype, offsets in morphs:
                out += text(jp) + text(en)
                out += bytes([panel, mtype])
                out += struct.pack("<i", len(offsets))
                for o in offsets:
                    if mtype == 0:
                        out += bytes([o[0]]) + \
                            struct.pack("<f", o[1])
                    elif mtype == 8:
                        out += bytes([o[0], o[1]]) + \
                            struct.pack("<28f", *o[2])
                    elif mtype == 2:
                        out += struct.pack("<h", o[0]) + \
                            struct.pack("<3f4f", *o[1], *o[2])
            return bytes(out)
        pmx_path = os.path.join(tmp, "barefoot-test.pmx")
        with open(pmx_path, "wb") as fh:
            fh.write(pmx_bytes(True))
        shod = read_pmx_foot(pmx_path)
        bare = read_pmx_foot(pmx_path, barefoot=True)
        assert abs(shod["sole_y"]) < 1e-6, shod
        assert abs(bare["sole_y"] - 0.05) < 1e-6, bare
        assert bare["barefoot_morph"] == "Shoesoff"
        assert not bare["barefoot_estimated"]
        with open(pmx_path, "wb") as fh:
            fh.write(pmx_bytes(False))
        est = read_pmx_foot(pmx_path, barefoot=True)
        assert est["barefoot_estimated"]
        assert abs(est["sole_y"] - 0.30) < 1e-6, est
        # barefoot guidance: Ryan's rule, accurate per detection
        assert bare["barefoot_height_correction"]  # root drop in group
        g = barefoot_guidance(bare)
        assert "Shoesoff" in g and "twice" in g and "OFF" in g
        g = barefoot_guidance({"barefoot_morph": "Boots off"})
        assert "does not separately fix" in g and "twice" in g
        g = barefoot_guidance(est)
        assert g.startswith("Only turn Barefoot mode on")
        assert "二重" in barefoot_guidance(bare, "ja")
        assert "二重" in barefoot_guidance(None, "ja")
        # --- v1.69.8 foot-lock convergence regression ---
        # Sustained deep section: IK at y=-2.2 for 61 frames
        # needs a +2.2 correction, past the +-1.5 cap. One pass
        # must converge to the target (old code emitted -0.7,
        # clamped to 0.0 with the dynamic floor, soles under);
        # an isolated one-frame dip keeps the cap and is
        # reported as cap-bound instead of silently passing.
        deep_recs = []
        for f in range(61):
            deep_recs.append(record("センター", f, y=0.0))
            deep_recs.append(record("左足ＩＫ", f, x=0, y=-2.2))
            deep_recs.append(record("右足ＩＫ", f, x=0, y=-2.2))
        deep_src = os.path.join(tmp, "deep.vmd")
        with open(deep_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(deep_recs)))
            for r in deep_recs:
                fh.write(r)
            fh.write(tail)
        dd, nd, _, _, _, _ = read_vmd(deep_src)
        adj = foot_lock_adjustments(dd, nd, list(range(61)), 0.0,
                                    1.0, ik_floor=-5.0)
        assert abs(adj[("左足ＩＫ", 30)] - 2.2) < 0.01, adj[("左足ＩＫ", 30)]
        assert adj[("__cap_bound__",)][0] == 0, adj[("__cap_bound__",)]
        fix(deep_src, out, 0, 60, 0.0, -5.0, dynamic=True,
            ankle_y=1.0)
        _, _, _, series, _, _ = read_vmd(out)
        ik = [y for name in ("左足ＩＫ", "右足ＩＫ")
              for y in series[name].values()]
        assert all(abs(y) < 0.01 for y in ik), ik[:3]
        iso_recs = []
        for f in range(61):
            iso_recs.append(record("センター", f, y=0.0))
            y = -2.2 if f == 30 else 0.0
            iso_recs.append(record("左足ＩＫ", f, x=0, y=y))
            iso_recs.append(record("右足ＩＫ", f, x=0, y=y))
        iso_src = os.path.join(tmp, "iso.vmd")
        with open(iso_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(iso_recs)))
            for r in iso_recs:
                fh.write(r)
            fh.write(tail)
        di, ni, _, _, _, _ = read_vmd(iso_src)
        adj = foot_lock_adjustments(di, ni, list(range(61)), 0.0,
                                    1.0, ik_floor=-5.0)
        # isolated dip: correction stays capped/smoothed, and
        # the leftover residual is reported, not silent
        assert adj[("左足ＩＫ", 30)] < 1.0, adj[("左足ＩＫ", 30)]
        assert adj[("__cap_bound__",)][0] >= 2, adj[("__cap_bound__",)]
        # --- v1.69.3 core regressions ---
        # NaN severity is not serious by default; quat sanitizing
        assert pct_severity(float("nan")) == 0
        assert count_severity(float("nan"), 100) == 0
        assert hover_severity(float("nan")) == 0
        assert _clean_quat((float("nan"), 0, 0, 1)) == (0, 0, 0, 1)
        assert _clean_quat((0, 0, 0, 0)) == (0, 0, 0, 1)
        q = _clean_quat((2.0, 0, 0, 2.0))
        assert abs(q[0] - 0.7071) < 1e-3 and abs(q[3] - 0.7071) < 1e-3
        # proper percentile: int(n*0.75) was the max for n <= 4
        assert _percentile([0.0, 0.0, 0.0, 4.0], 0.75) == 1.0
        assert _percentile([0.0, 10.0], 0.75) == 7.5
        # dynamic clamp allows the negative planted offset
        assert _dynamic_ik_floor(0.0, {"sole_y": 0.776}) == -0.776
        assert _dynamic_ik_floor(5.0, {"sole_y": -0.3}) == 0.0
        assert _dynamic_ik_floor(-2.0, {"sole_y": 0.7}) == -2.0
        # sparse IK keys: speed from nearest previous kept key / gap
        sparse = {0: (0.0, -1.0, 0.0, (0, 0, 0, 1)),
                  10: (2.0, -1.0, 0.0, (0, 0, 0, 1)),
                  20: (3.0, -1.0, 0.0, (0, 0, 0, 1))}
        planted = _planted_frames(sparse, list(range(21)), 0.0, 1.0)
        assert planted[10] is False  # 2 units / 10 frames = fast
        assert planted[20] is True   # 1 unit / 10 frames = planted
        # XZ slide lock must not bridge a cut
        cut_recs = []
        for f in range(22):
            x = 0.0 if f < 10 else 10.0
            cut_recs.append(record("センター", f, y=0.0))
            cut_recs.append(record("左足ＩＫ", f, x=x, y=-1.0))
            cut_recs.append(record("右足ＩＫ", f, x=x, y=-1.0))
        cut_src = os.path.join(tmp, "cut.vmd")
        with open(cut_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(cut_recs)))
            for r in cut_recs:
                fh.write(r)
            fh.write(tail)
        dc, nc, _, _, _, _ = read_vmd(cut_src)
        kept_cut = list(range(10)) + list(range(12, 22))
        adj = foot_lock_adjustments(dc, nc, kept_cut, 0.0, 1.0)
        for f in kept_cut:
            dx, dz = adj.get(("左足ＩＫ", f, "xz"), (0.0, 0.0))
            assert abs(dx) < 0.01, (f, dx)  # no teleport across cut
        # NaN/inf/non-unit IK quaternions do not poison anything
        bad_recs = []
        for f in range(61):
            bad_recs.append(record("センター", f, y=2.0))
            for nm in ("左足ＩＫ", "右足ＩＫ"):
                rec = bytearray(record(nm, f, x=0, y=-1.0))
                quat = [(float("nan"), 0, 0, 1),
                        (float("inf"), 0, 0, 1),
                        (2.0, 0, 0, 2.0)][f % 3]
                struct.pack_into("<4f", rec, 31, *quat)
                bad_recs.append(bytes(rec))
        bad_src = os.path.join(tmp, "badquat.vmd")
        with open(bad_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(bad_recs)))
            for r in bad_recs:
                fh.write(r)
            fh.write(tail)
        db, nb, _, _, _, _ = read_vmd(bad_src)
        adj = foot_lock_adjustments(db, nb, list(range(61)), 1.0,
                                    1.0, foot)
        assert all(math.isfinite(v) for v in adj.values()
                   if isinstance(v, float))
        assert math.isfinite(reach_center_drop(
            db, nb, list(range(61)), 1.0, 1.0, foot))
        best = optimize_center_lift(db, nb, list(range(61)), 1.0,
                                    -0.95, foot=foot, ankle_y=1.0)
        assert best is not None and math.isfinite(best[0]), best
        stats = planted_sole_stats(db, nb, list(range(61)), 1.0,
                                   -0.95, 0.0, foot=foot,
                                   ankle_y=1.0)
        assert stats is not None
        assert math.isfinite(stats["median"])
        # despike + foot-lock: correction against processed signal,
        # so the repaired dip frame plants instead of hovering
        dip_recs = []
        for f in range(61):
            dip_recs.append(record("センター", f, y=-1.0))
            y = -3.0 if f == 30 else -1.0
            dip_recs.append(record("左足ＩＫ", f, x=0, y=y))
            dip_recs.append(record("右足ＩＫ", f, x=0, y=y))
        dip_src = os.path.join(tmp, "dip.vmd")
        with open(dip_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(dip_recs)))
            for r in dip_recs:
                fh.write(r)
            fh.write(tail)
        fix(dip_src, out, 0, 60, 0.0, 0.0, dynamic=True,
            ankle_y=1.0, foot=foot, despike=0.3)
        _, _, _, dip_series, _, _ = read_vmd(out)
        assert abs(dip_series["左足ＩＫ"][30] - (-0.04)) < 0.05, \
            dip_series["左足ＩＫ"][30]
        dd, nd, _, _, _, _ = read_vmd(dip_src)
        stats = planted_sole_stats(dd, nd, list(range(61)), 0.0,
                                   0.0, 0.0, despike=0.3, foot=foot,
                                   ankle_y=1.0, dynamic=True)
        assert stats is not None and abs(stats["median"]) < 0.05
        assert stats["hover_pct"] < 10.0, stats
        # sole above floor in rest pose: dynamic clamp lets the
        # planted offset go negative instead of hovering sole_y
        high_sole = dict(foot, sole_y=0.776)
        fix(dip_src, out, 0, 60, 0.0, 0.0, dynamic=True,
            ankle_y=1.0, foot=high_sole)
        _, _, _, hs_series, _, _ = read_vmd(out)
        assert hs_series["左足ＩＫ"][10] < -0.7, hs_series["左足ＩＫ"][10]
        # Auto center search reaches the slider minimum: a body
        # captured 5 too high needs Center -5, not the old -3.1 cap
        tall_recs = []
        for f in range(61):
            tall_recs.append(record("センター", f, y=5.0))
            tall_recs.append(record("左足ＩＫ", f, x=0, y=-1.0))
            tall_recs.append(record("右足ＩＫ", f, x=0, y=-1.0))
        tall_src = os.path.join(tmp, "tall.vmd")
        with open(tall_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(tall_recs)))
            for r in tall_recs:
                fh.write(r)
            fh.write(tail)
        dt, nt, _, _, _, _ = read_vmd(tall_src)
        best = optimize_center_lift(dt, nt, list(range(61)), 1.0,
                                    -0.95, foot=foot, ankle_y=1.0)
        assert best is not None and best[1]["total_center"] <= -4.9, best
        assert abs(best[1]["median"]) < 0.1, best
        # verdict accounting: Center +5 with foot-lock hovers,
        # enough negative Center without foot-lock plants
        stats = planted_sole_stats(dt, nt, list(range(61)), 1.0,
                                   -0.95, 5.0, foot=foot,
                                   ankle_y=1.0, dynamic=True)
        assert stats["hover_pct"] > 90.0, stats
        stats = planted_sole_stats(dt, nt, list(range(61)), 1.0,
                                   -0.95, -5.0, foot=foot,
                                   ankle_y=1.0, dynamic=False)
        assert stats["hover_pct"] < 10.0, stats
        # No dead zone: with foot-lock on, every Center lift
        # value shifts the net body offset by the same amount
        totals = []
        for c in (-1.0, -0.5, 0.0, 0.4):
            st = planted_sole_stats(dt, nt, list(range(61)), 1.0,
                                    -0.95, c, foot=foot,
                                    ankle_y=1.0, dynamic=True)
            totals.append(st["total_center"])
        assert all(abs((totals[i + 1] - totals[i]) - d) < 1e-9
                   for i, d in enumerate((0.5, 0.5, 0.4))), totals
        # Auto never suggests -0.0, and a body captured low is
        # stood up straighter (positive Center) rather than left
        # crouching with bent knees (Ryan, 2026-12-28)
        low_recs = []
        for f in range(61):
            low_recs.append(record("センター", f, y=-1.0))
            low_recs.append(record("左足ＩＫ", f, x=0, y=-1.0))
            low_recs.append(record("右足ＩＫ", f, x=0, y=-1.0))
        low_src = os.path.join(tmp, "low.vmd")
        with open(low_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(low_recs)))
            for r in low_recs:
                fh.write(r)
            fh.write(tail)
        dl, nl, _, _, _, _ = read_vmd(low_src)
        best = optimize_center_lift(dl, nl, list(range(61)), 0.0,
                                    0.0, foot=foot, ankle_y=1.0)
        assert best is not None
        assert best[0] >= 0.0, best
        assert math.copysign(1.0, best[0]) > 0, best
        # settings migration: the VMD Fixer folder (pre-rename) wins
        # over ~/.fix-vmd.json; either copies to the Kinect VMD
        # Polish path, old files kept, corrupt new file safe
        global CONFIG, LEGACY_CONFIG, LEGACY_CONFIGS
        saved_paths = CONFIG, LEGACY_CONFIG, LEGACY_CONFIGS
        try:
            prev = os.path.join(tmp, "VMD Fixer", "settings.json")
            os.makedirs(os.path.dirname(prev))
            LEGACY_CONFIG = os.path.join(tmp, ".fix-vmd.json")
            LEGACY_CONFIGS = [prev, LEGACY_CONFIG]
            CONFIG = os.path.join(tmp, "Kinect VMD Polish",
                                  "settings.json")
            with open(LEGACY_CONFIG, "w", encoding="utf-8") as fh:
                json.dump({"easy_mode": False,
                           "presets": {"old": {"raise": 9.0}}}, fh)
            with open(prev, "w", encoding="utf-8") as fh:
                json.dump({"easy_mode": True,
                           "presets": {"mine": {"raise": 2.0}}}, fh)
            cfg = load_config()
            assert cfg["easy_mode"] is True
            assert cfg["presets"]["mine"]["raise"] == 2.0
            assert "old" not in cfg["presets"]
            assert os.path.exists(CONFIG) and os.path.exists(prev)
            assert os.path.exists(LEGACY_CONFIG)
            # legacy-only: no VMD Fixer file, ~/.fix-vmd.json migrates
            os.remove(CONFIG)
            os.remove(prev)
            cfg = load_config()
            assert cfg["presets"]["old"]["raise"] == 9.0
            assert os.path.exists(CONFIG)
            with open(CONFIG, "w", encoding="utf-8") as fh:
                fh.write("{broken")
            cfg = load_config()
            # corrupt current file falls back to the intact
            # legacy backup instead of ignoring it (v1.69.5)
            assert cfg["easy_mode"] is False
            assert cfg["presets"]["old"]["raise"] == 9.0
            assert os.path.exists(CONFIG + ".bak")
            assert os.path.exists(CONFIG)  # healed from backup
            # a directory at the settings path is never renamed
            os.remove(CONFIG)
            os.makedirs(CONFIG)
            cfg = load_config()
            assert os.path.isdir(CONFIG)
            assert cfg["presets"]["old"]["raise"] == 9.0
            os.rmdir(CONFIG)
        finally:
            CONFIG, LEGACY_CONFIG, LEGACY_CONFIGS = saved_paths
    # Verdict severity is a percent of kept frames: 35 in a
    # 548-frame motion (6%) is trivial, in a 60-frame clip serious.
    assert count_severity(0, 548) == 0
    assert count_severity(35, 548) == 1   # 6%: barely anything
    assert count_severity(35, 60) == 3    # 58% of a short clip
    assert count_severity(100, 548) == 2  # 18%
    assert count_severity(300, 548) == 3  # 55%
    assert count_severity(54, 548) == 1   # just under 10%
    assert count_severity(55, 548) == 2   # just over 10%
    assert hover_severity(0.1) == 0
    assert hover_severity(0.25) == 1
    assert hover_severity(0.7) == 2
    assert hover_severity(1.2) == 3
    # Default output name carries the loaded model after _fixed,
    # sanitized (spaces, illegal chars, version/_EN suffixes, cap);
    # no model keeps the plain _fixed default.
    assert sanitize_model_name(
        "Miku_Honey_Whip_Crime_v1.21.pmx") == "Miku_Honey_Whip_Crime"
    assert sanitize_model_name(
        "/models/Miku Honey Whip Crime v1.21_EN.pmx") == \
        "Miku_Honey_Whip_Crime"
    assert sanitize_model_name('Bad<>:"|?*Name.pmx') == "BadName"
    assert sanitize_model_name("") == ""
    assert sanitize_model_name(None) == ""
    assert len(sanitize_model_name("A" * 80 + ".pmx")) == 48
    assert default_output_path("/nope/gg.vmd").endswith(
        "gg_fixed.vmd")
    assert default_output_path(
        "/nope/gg.vmd", "Miku_Honey_Whip_Crime_v1.21.pmx").endswith(
        "gg_fixed_Miku_Honey_Whip_Crime.vmd")
    # --- v1.69.4 CLI/naming/PMX regressions ---
    # sanitizer: bare trailing numbers are part of the name;
    # only vX.Y/_EN strip; DEL/bidi controls never survive
    assert sanitize_model_name("Model 39.pmx") == "Model_39"
    assert sanitize_model_name("Miku_2024.pmx") == "Miku_2024"
    assert sanitize_model_name("Miku_v2.pmx") == "Miku"
    assert sanitize_model_name("Miku v1.21 EN.pmx") == "Miku"
    assert sanitize_model_name("Mi\x7fku\u202e.pmx") == "Miku"
    assert sanitize_model_name("Mi\u2066ku\u200f.pmx") == "Miku"
    # barefoot morph picker decoys
    decoys = [("ブーツ色", "Boots color", 4, 8, [])]
    assert _barefoot_morphs(decoys) == (None, None)
    decoys = [("", "Barefoot (socks too)", 4, 0, [])]
    assert _barefoot_morphs(decoys) == (0, None)
    decoys = [("", "Socks off", 4, 0, []),
              ("", "Stockings off", 4, 0, [])]
    assert _barefoot_morphs(decoys) == (None, None)
    # explicit Barefoot height beats a generic position adjust,
    # wherever each sits in the list
    decoys = [("", "Boots off", 4, 0, []),
              ("位置調整", "Position adjustment", 4, 2, []),
              ("", "Barefoot height", 4, 2, [])]
    assert _barefoot_morphs(decoys) == (0, 2)
    decoys = [("", "Barefoot height", 4, 2, []),
              ("位置調整", "Position adjustment", 4, 2, []),
              ("", "Boots off", 4, 0, [])]
    assert _barefoot_morphs(decoys) == (2, 0)
    # preset import validation
    clean, error = _parse_preset_import({"Mine": {"raise": 1.0}})
    assert error is None and clean == {"Mine": {"raise": 1.0}}
    clean, error = _parse_preset_import(
        {" Mine ": {"raise": 1.0}, "Mine": {"raise": 2.0}})
    assert clean is None and "duplicate" in error
    clean, error = _parse_preset_import(
        {"raise": 1.0, "floor": 0.0, "presets": {"a": {}},
         "recent": [], "dismissed_popups": {}})
    assert clean is None and "settings" in error
    clean, error = _parse_preset_import({"Mine": 3})
    assert clean is None and error
    try:
        json.loads('{"a": {}, "a": {}}',
                   object_pairs_hook=_reject_duplicate_keys)
        raise AssertionError("duplicate JSON keys accepted")
    except ValueError:
        pass
    # CLI errors are clean SystemExit, never a GUI launch or a
    # silently ignored flag/output overwrite
    import contextlib
    import io
    def cli_error(argv, label):
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                main(argv)
        except SystemExit as e:
            assert e.code not in (0, None), label
            return
        raise AssertionError(f"expected CLI error: {label}")
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.vmd")
        with open(src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(recs)))
            for r in recs:
                fh.write(r)
            fh.write(tail)
        out = os.path.join(tmp, "out.vmd")
        cli_error([src, out, "--barefoot"], "barefoot without model")
        not_pmx = os.path.join(tmp, "model.pmx")
        with open(not_pmx, "w", encoding="utf-8") as fh:
            fh.write("not a model")
        cli_error([src, out, "--model", not_pmx], "non-PMX model")
        empty = os.path.join(tmp, "empty.pmx")
        open(empty, "wb").close()
        cli_error([src, out, "--model", empty], "empty model")
        for argv in (["--stats"], ["--preset", "x"], ["--barefoot"],
                     ["--force"], ["--foot-lift", "1"]):
            cli_error(argv, f"flags without input {argv}")
        cli_error(["--stats", src, "extra"], "stats extra arg")
        cli_error(["--stats", src, "--force"], "stats extra flag")
        cli_error(["--selftest", "extra"], "selftest extra arg")
        # explicit output refuses to overwrite without --force
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("sentinel")
        cli_error([src, out], "output exists")
        assert open(out, encoding="utf-8").read() == "sentinel"
        with contextlib.redirect_stdout(io.StringIO()):
            assert main([src, out, "--force"]) == 0
        assert read_vmd(out)[4] == 60
        # CLI writes the settings note by default (saved toggle
        # defaults on), --no-settings-note suppresses it, and a
        # saved write_note=false suppresses it too
        cli_note = os.path.splitext(out)[0] + "_settings.txt"
        assert os.path.exists(cli_note), cli_note
        os.remove(cli_note)
        with contextlib.redirect_stdout(io.StringIO()):
            assert main([src, out, "--force",
                         "--no-settings-note"]) == 0
        assert not os.path.exists(cli_note)
        saved_paths = CONFIG, LEGACY_CONFIG, LEGACY_CONFIGS
        try:
            CONFIG = os.path.join(tmp, "note-off.json")
            LEGACY_CONFIG = os.path.join(tmp, "legacy2.json")
            LEGACY_CONFIGS = [LEGACY_CONFIG]
            with open(CONFIG, "w", encoding="utf-8") as fh:
                json.dump({"write_note": False}, fh)
            with contextlib.redirect_stdout(io.StringIO()):
                assert main([src, out, "--force"]) == 0
            assert not os.path.exists(cli_note)
            assert load_config()["write_note"] is False
        finally:
            CONFIG, LEGACY_CONFIG, LEGACY_CONFIGS = saved_paths
        # settings file is protected even with --force, and a
        # preset's barefoot without --model errors too
        saved_paths = CONFIG, LEGACY_CONFIG, LEGACY_CONFIGS
        try:
            CONFIG = os.path.join(tmp, "settings.json")
            LEGACY_CONFIG = os.path.join(tmp, "legacy.json")
            LEGACY_CONFIGS = [LEGACY_CONFIG]
            with open(CONFIG, "w", encoding="utf-8") as fh:
                json.dump({"presets": {"bf": {"barefoot": True}}}, fh)
            cli_error([src, CONFIG, "--force"],
                      "overwrite settings")
            assert "bf" in open(CONFIG, encoding="utf-8").read()
            cli_error([src, out, "--preset", "bf", "--force"],
                      "preset barefoot without model")
        finally:
            CONFIG, LEGACY_CONFIG, LEGACY_CONFIGS = saved_paths
        # settings note numbers instead of overwriting
        note1 = write_settings_note(out, {"version": "x"})
        note2 = write_settings_note(out, {"version": "y"})
        assert note1 != note2 and os.path.exists(note1)
        assert "(2)" in note2, note2
    # --- v1.69.9 regressions ---
    # "Shoes on" is the opposite toggle; heels/sandals count;
    # an unrelated height morph is not a barefoot companion
    assert _barefoot_morphs(
        [("", "Shoes on", 4, 0, [])]) == (None, None)
    assert _barefoot_morphs(
        [("", "Heels off", 4, 0, [])])[0] == 0
    assert _barefoot_morphs(
        [("", "Boots off", 4, 0, []),
         ("", "Camera height", 4, 2, [])]) == (0, None)
    # parse_cuts: plain digits only
    for bad in ("10--5", "1_0-20", "-5-10"):
        try:
            parse_cuts(bad)
            raise AssertionError(f"parse_cuts accepted {bad!r}")
        except ValueError:
            pass
    assert parse_cuts("10-20, 30-40") == [(10, 20), (30, 40)]
    # long source names: default output basename stays writable
    long_out = default_output_path(
        "/nope/" + "a" * 240 + ".vmd", "Some Model.pmx")
    assert len(os.path.basename(long_out).encode()) <= 200
    # settings note: CR in a value cannot forge a key line
    note_text = settings_note_text(
        {"version": "x", "barefoot_morph": "a\rstart: 999",
         "start": 5})
    assert "\rstart" not in note_text
    # append: extra not starting at frame 0 leaves no dead gap
    with tempfile.TemporaryDirectory() as tmp:
        def write_motion(path, frames):
            with open(path, "wb") as fh:
                fh.write(header[:50])
                fh.write(struct.pack("<I", len(frames)))
                for f in frames:
                    fh.write(record("センター", f))
                fh.write(tail)
        base_p = os.path.join(tmp, "base.vmd")
        extra_p = os.path.join(tmp, "extra.vmd")
        joined_p = os.path.join(tmp, "joined.vmd")
        write_motion(base_p, [0, 10])
        write_motion(extra_p, [100, 110])
        append_motion(base_p, extra_p, joined_p)
        assert read_vmd(joined_p)[4] == 21, read_vmd(joined_p)[4]
        # dangling symlink: unique_path must not hand it back
        link = os.path.join(tmp, "gg_fixed.vmd")
        try:
            os.symlink(os.path.join(tmp, "nowhere.vmd"), link)
            assert unique_path(link) != link
        except (OSError, NotImplementedError):
            pass
    # motion_jitter must read the bone records, not the tail
    # (starting at read_vmd's tail offset always returned 0, so
    # Auto smoothing measured nothing)
    jitter_recs = []
    for f in range(21):
        rec = bytearray(record("左腕", f))
        angle = 0.2 if f % 2 else -0.2
        struct.pack_into("<4f", rec, 31, math.sin(angle), 0, 0,
                         math.cos(angle))
        jitter_recs.append(bytes(rec))
    with tempfile.TemporaryDirectory() as tmp:
        jitter_src = os.path.join(tmp, "jitter.vmd")
        with open(jitter_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(jitter_recs)))
            for r in jitter_recs:
                fh.write(r)
            fh.write(tail)
        assert motion_jitter(jitter_src, 0, 20) > 0.1
        # Auto center optimizer: body too high, chosen center must
        # score at least as well as Center lift 0 / manual -0.66
        high_src = os.path.join(tmp, "high2.vmd")
        with open(high_src, "wb") as fh:
            fh.write(header[:50])
            fh.write(struct.pack("<I", len(high_recs)))
            for r in high_recs:
                fh.write(r)
            fh.write(tail)
        dh, nh, _, _, _, _ = read_vmd(high_src)
        best = optimize_center_lift(
            dh, nh, list(range(61)), 1.0, -0.95, foot=foot,
            ankle_y=1.0)
        assert best is not None and best[1]["total_center"] < -1.0, best
        for manual in (0.0, -0.66):
            stats = planted_sole_stats(
                dh, nh, list(range(61)), 1.0, -0.95, manual,
                foot=foot, ankle_y=1.0)
            assert best[1]["score"] <= stats["score"] + 1e-9, \
                (best, manual, stats)
    # Window geometry: sensible centered default relative to the
    # screen, remembered geometry reused but clamped on-screen,
    # dialogs centered on the parent and clamped (the Auto dialog
    # used to open half-clipped at the top-left corner)
    w, h, x, y = _initial_geometry(1920, 1080, {})
    assert (w, h) == (1280, 929) and x == 320 and 0 <= y <= 60, \
        (w, h, x, y)
    w, h, x, y = _initial_geometry(1366, 768, {})
    assert w <= 1350 and h <= 720 and x >= 8 and y >= 8, (w, h, x, y)
    saved = {"geometry_saved": True, "width": 1100, "height": 800,
             "x": 5000, "y": -400}
    w, h, x, y = _initial_geometry(1920, 1080, saved)
    assert (w, h) == (1100, 800) and x + w <= 1920 and y >= 8, \
        (w, h, x, y)
    dx, dy = _dialog_position(0, 0, 900, 640, 400, 300, 1366, 768)
    assert dx == 250 and dy == 170, (dx, dy)
    dx, dy = _dialog_position(1200, 700, 900, 640, 400, 300,
                              1366, 768)
    assert dx + 400 <= 1366 and dy + 300 <= 768, (dx, dy)
    cfg = _sanitize_config({"geometry_saved": True, "x": 120,
                            "y": "up", "width": 1100, "height": 800})
    assert cfg["geometry_saved"] is True and cfg["x"] == 120
    assert cfg["y"] is None
    # Responsive layout: controls cap and center on wide windows
    # (maximized rows used to stretch label/slider/value/Auto
    # across the whole screen), full width on narrow ones
    assert _content_width(700) == 700
    assert _content_width(MAX_CONTENT_WIDTH) == MAX_CONTENT_WIDTH
    assert _content_width(1920) == MAX_CONTENT_WIDTH
    assert _content_padx(700) == 8
    assert _content_padx(MAX_CONTENT_WIDTH + 16) == 8
    assert _content_padx(1920) == (1920 - MAX_CONTENT_WIDTH) // 2
    for avail in (900, 1280, 1920, 2560):
        assert avail - 2 * _content_padx(avail) <= MAX_CONTENT_WIDTH
    print("selftest passed")
    return 0


def parse_cuts(text):
    """Parse "100-150,600-700" into [(100, 150), (600, 700)]."""
    cuts = []
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        a, sep, b = part.partition("-")
        if not sep:
            raise ValueError(f"bad cut section: {part!r} (want FIRST-LAST)")
        try:
            # int() alone accepts "10--5" (b=-5) and "1_0";
            # frame numbers are plain digits only
            if not (a.strip().isdigit() and b.strip().isdigit()):
                raise ValueError
            a, b = int(a), int(b)
        except ValueError:
            raise ValueError(
                f"bad cut section: {part!r} (want FIRST-LAST, "
                "frame numbers cannot be negative)")
        cuts.append((min(a, b), max(a, b)))
    return merge_cuts(cuts)


def main(argv=None):
    """No arguments: open the GUI. With arguments, clean one file
    from the command line (same engine, never overwrites the source
    unless --force is given)."""
    import argparse
    parser = argparse.ArgumentParser(
        prog="fix-vmd-gui.py",
        description="Kinect VMD Polish: clean up a Kinect-captured "
                    "MikuMikuDance motion (.vmd) file.")
    parser.add_argument("input", nargs="?", help="motion file to clean")
    parser.add_argument("output", nargs="?",
                        help="output file (default: <name>_fixed.vmd, "
                             "or <name>_fixed_<Model>.vmd with --model)")
    parser.add_argument("--start", type=int, default=None)
    parser.add_argument("--end", type=int, default=None)
    parser.add_argument("--foot-lift", type=float, default=None)
    parser.add_argument("--floor", type=float, default=None)
    parser.add_argument("--center-lift", type=float, default=None)
    parser.add_argument("--smooth", type=int, default=None)
    parser.add_argument("--thin", type=int, default=None)
    parser.add_argument("--speed", type=float, default=None)
    parser.add_argument("--stabilize", type=float, default=None)
    parser.add_argument("--loop-fade", type=int, default=None)
    parser.add_argument("--mirror", action="store_true")
    parser.add_argument("--remove-frozen", action="store_true")
    parser.add_argument("--foot-lock", action="store_true",
                        help="dynamic foot-lock (needs --model)")
    parser.add_argument("--model", help="PMX model for sole geometry and leg reach")
    parser.add_argument("--barefoot", action="store_true",
                        help="measure the model's sole with its "
                             "barefoot/shoes-off morph applied "
                             "(needs --model)")
    parser.add_argument("--preset", help="saved preset name to apply first")
    parser.add_argument("--model-name",
                        help="write this model name into the motion header")
    parser.add_argument("--linear-interp", action="store_true")
    parser.add_argument("--strip-single", action="store_true",
                        help="drop bones with a single keyframe")
    parser.add_argument("--smart-thin", action="store_true",
                        help="keep height peaks when thinning")
    parser.add_argument("--despike", type=float, default=None,
                        help="spike repair threshold (0 = off)")
    parser.add_argument("--version", action="version",
                        version=f"Kinect VMD Polish {VERSION}")
    parser.add_argument("--selftest", action="store_true",
                        help="run the built-in synthetic test and exit")
    parser.add_argument("--cuts", default=None,
                        help='sections to cut, e.g. "100-150,600-700"')
    parser.add_argument("--stats", action="store_true",
                        help="print motion stats as JSON and exit")
    parser.add_argument("--no-settings-note", action="store_true",
                        help="do not write the settings note (.txt) "
                             "beside the output (default: follow "
                             "the saved Settings toggle, on unless "
                             "turned off there)")
    parser.add_argument("--force", action="store_true",
                        help="allow overwriting an existing output "
                             "file (never the model or settings)")
    args = parser.parse_args(argv)
    # Which option flags were actually given? Flags without an
    # input used to launch the GUI and silently ignore them, and
    # --stats/--selftest ignored extra arguments the same way.
    option_flags = [name for name in (
        "start", "end", "foot_lift", "floor", "center_lift",
        "smooth", "thin", "speed", "stabilize", "loop_fade",
        "mirror", "remove_frozen", "foot_lock", "model",
        "barefoot", "preset", "model_name", "linear_interp",
        "strip_single", "smart_thin", "despike", "cuts", "force",
        "no_settings_note")
        if getattr(args, name) not in (None, False)]
    if args.selftest:
        if args.input or args.output or args.stats or option_flags:
            parser.error("--selftest takes no other arguments")
        return selftest()
    if args.stats:
        if not args.input:
            parser.error("--stats needs an input motion file")
        if args.output or option_flags:
            parser.error("--stats takes only an input motion file")
        try:
            print(json.dumps(motion_stats(args.input), indent=2,
                             ensure_ascii=False))
        except (OSError, ValueError) as e:
            parser.error(str(e))
        return 0
    if not args.input:
        if option_flags or args.output:
            parser.error("those options need an input motion file "
                         "(run with no arguments for the GUI)")
        App().mainloop()
        return 0
    if args.start is None:
        args.start = 0
    if args.cuts is None:
        args.cuts = ""
    try:
        _, _, _, _, last, _ = read_vmd(args.input)
    except (OSError, ValueError) as e:
        parser.error(str(e))
    end = last if args.end is None else min(args.end, last)
    if args.preset is not None:
        values = load_config().get("presets", {}).get(args.preset)
        if values is None:
            parser.error(f"no saved preset named {args.preset!r}")
        # preset fills only settings the command line did not set;
        # explicit flags win (they used to be silently overridden)
        if args.foot_lift is None:
            args.foot_lift = values.get("raise")
        if args.floor is None:
            args.floor = values.get("floor")
        if args.center_lift is None:
            args.center_lift = values.get("center_lift")
        if args.smooth is None:
            args.smooth = values.get("smooth")
        if args.thin is None:
            args.thin = values.get("thin")
        if args.speed is None:
            args.speed = values.get("speed")
        if args.stabilize is None:
            args.stabilize = values.get("stabilize")
        if args.loop_fade is None:
            args.loop_fade = values.get("loop_fade")
        if args.despike is None:
            args.despike = values.get("despike")
        args.mirror = args.mirror or values.get("mirror", False)
        args.remove_frozen = (args.remove_frozen
                              or values.get("remove_frozen", False))
        args.linear_interp = (args.linear_interp
                              or values.get("linear_interp", False))
        args.foot_lock = args.foot_lock or values.get("dynamic", False)
        args.smart_thin = args.smart_thin or values.get("smart_thin", False)
        args.strip_single = (args.strip_single
                             or values.get("strip_single", False))
        args.barefoot = (args.barefoot
                         or values.get("barefoot", False))
    # defaults for anything neither the command line nor a preset set
    for attr, default in (("foot_lift", 0.0), ("floor", 0.0),
                          ("center_lift", 0.0), ("smooth", 0),
                          ("thin", 1), ("speed", 1.0),
                          ("stabilize", 0.0), ("loop_fade", 0),
                          ("despike", 0.0)):
        if getattr(args, attr) is None:
            setattr(args, attr, default)
    # --barefoot without --model (flag or preset) used to be
    # silently ignored; same clean error as --foot-lock.
    if args.barefoot and not args.model:
        parser.error("--barefoot needs --model with ankle bones")
    try:
        foot = read_pmx_foot(args.model,
                             barefoot=args.barefoot) \
            if args.model else None
        ankle = foot["ankle_y"] if foot else None
    except (OSError, ValueError) as e:
        parser.error(str(e))
    if args.model and foot is None:
        # A non-PMX/empty --model used to be silently ignored
        # while the output still got tagged with its name.
        parser.error(f"--model {args.model!r} is not a PMX model "
                     "with ankle bones (左足首 / 右足首)")
    if args.foot_lock and ankle is None:
        parser.error("--foot-lock needs --model with ankle bones")
    dst = args.output or default_output_path(
        args.input, args.model or args.model_name)
    # An explicit output used to silently overwrite whatever was
    # there, including the model file and settings.json.
    protected = [args.model] if args.model else []
    protected += [CONFIG] + LEGACY_CONFIGS
    for path in protected:
        if path and (same_path(dst, path) or
                     os.path.realpath(dst) == os.path.realpath(path)):
            parser.error("output would overwrite the model or "
                         "settings file; choose another output")
    if os.path.isdir(dst):
        parser.error(f"output {dst!r} is a folder; choose a file name")
    if same_path(dst, args.input) and not args.force:
        parser.error("output would overwrite the input; use --force to allow it")
    if args.output and os.path.exists(dst) and not args.force:
        parser.error(f"output {dst!r} already exists; "
                     "use --force to overwrite it")
    try:
        cuts = parse_cuts(args.cuts)
    except ValueError as e:
        parser.error(str(e))
    try:
        n = fix(args.input, dst, args.start, end, args.foot_lift, args.floor,
            remove_frozen=args.remove_frozen, cuts=cuts, dynamic=args.foot_lock,
            ankle_y=ankle or 1.0, smooth=args.smooth, thin=args.thin,
            center_lift=args.center_lift, mirror=args.mirror,
            speed=args.speed, stabilize=args.stabilize,
            loop_fade=args.loop_fade, linear_interp=args.linear_interp,
            despike=args.despike, smart_thin=args.smart_thin,
            strip_single=args.strip_single,
                model_name=args.model_name, foot=foot)
    except (OSError, ValueError) as e:
        parser.error(str(e))
    print(f"{dst}: {n} bone frames")
    if not args.no_settings_note and \
            load_config().get("write_note", True):
        try:
            note_path = write_settings_note(dst, {
                "version": VERSION,
                "date": datetime.date.today().isoformat(),
                "source": args.input, "output": dst,
                "start": args.start, "end": end,
                "raise": args.foot_lift, "floor": args.floor,
                "center_lift": args.center_lift,
                "smooth": args.smooth, "thin": args.thin,
                "dynamic": args.foot_lock,
                "remove_frozen": args.remove_frozen,
                "cuts": cuts, "mirror": args.mirror,
                "speed": args.speed, "stabilize": args.stabilize,
                "loop_fade": args.loop_fade,
                "linear_interp": args.linear_interp,
                "strip_single": args.strip_single,
                "smart_thin": args.smart_thin,
                "despike": args.despike,
                "barefoot": args.barefoot,
                "barefoot_morph": (foot.get("barefoot_morph", "")
                                   if foot else ""),
                "model": args.model or "",
                "ankle_y": round(ankle, 3) if ankle else "",
                "bone_frames": n})
            print(f"Settings note: {note_path}")
        except OSError as e:
            print(f"Could not write settings note: {e}")
    if foot and foot.get("barefoot_note"):
        print(f"Model sole at {foot['sole_y']:.2f}: "
              f"{foot['barefoot_note']}")
        print(barefoot_guidance(foot))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
