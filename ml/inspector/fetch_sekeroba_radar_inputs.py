"""Fetch only the measurement and metadata members needed by the local ISCE2 run."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import cached_property
from io import RawIOBase
from case_paths import source_manifest

import json
import os
from pathlib import Path
import struct
import tempfile
import sys
import zlib
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import requests
from shapely.geometry import Polygon, Point

from fetch_sekeroba_slc import RAW, ASF_HOSTS, CDN_HOST
from sekeroba_slc_prefix import compact_header

CENTER = Point(36.783344, 37.270502)
INVENTORY = RAW / "asf_radar_control_scenes.geojson"


class RemoteArchive(RawIOBase):
    def __init__(self, scene, session, token):
        self.scene = scene
        self.session = session
        self.token = token
        self.pos = 0
        self.size = int(scene["bytes"])

    @cached_property
    def url(self):
        url = self.scene["url"]
        for _ in range(4):
            location = urlsplit(url)
            if location.scheme != "https" or location.hostname not in ASF_HOSTS | {CDN_HOST}:
                raise ValueError("Unexpected ASF archive host")
            if location.hostname == CDN_HOST:
                return url
            try:
                with self.session.get(url, headers={"Authorization": f"Bearer {self.token}", "Range": "bytes=0-0"},
                                      stream=True, allow_redirects=False, timeout=25) as r:
                    if not r.is_redirect:
                        raise RuntimeError(f"ASF returned HTTP {r.status_code} for {self.scene['sceneName']}")
                    url = urljoin(url, r.headers["Location"])
            except requests.RequestException as error:
                raise RuntimeError(f"ASF request failed: {type(error).__name__}") from None
        raise RuntimeError("Too many ASF archive redirects")

    def get_range(self, begin, end):
        headers = {"Range": f"bytes={begin}-{end}"}
        for attempt in range(2):
            try:
                with self.session.get(self.url, headers=headers, stream=True, allow_redirects=False,
                                      timeout=(25,45)) as r:
                    expect = f"bytes {begin}-{end}/{self.size}"
                    if r.status_code != 206 or r.headers.get("Content-Range") != expect:
                        raise RuntimeError(f"ASF returned an unexpected byte range (HTTP {r.status_code})")
                    return r.content
            except requests.RequestException as error:
                if attempt:
                    raise RuntimeError(f"ASF range read failed: {type(error).__name__}") from None

    def read(self, n=-1):
        if n == 0 or self.pos >= self.size:
            return b""
        end = self.size - 1 if n == -1 else min(self.size - 1, self.pos + n - 1)
        data = self.get_range(self.pos, end)
        self.pos += len(data)
        return data

    def seek(self, offset, mode=0):
        self.pos = (0, self.pos, self.size)[mode] + offset
        if self.pos < 0:
            raise ValueError("Negative archive offset")
        return self.pos

    def tell(self):
        return self.pos

    def seekable(self):
        return True

    def readable(self):
        return True


def burst_index(metadata):
    root = ET.fromstring(metadata)
    lines = int(root.findtext(".//linesPerBurst"))
    points = {}
    for row in root.findall(".//geolocationGridPoint"):
        line, col = (int(row.findtext(key)) for key in ("line", "pixel"))
        lon, lat = (float(row.findtext(key)) for key in ("longitude", "latitude"))
        points.setdefault(line, {})[col] = (lon, lat)
    for i, (a,b) in enumerate(zip(sorted(points), sorted(points)[1:])):
        first, last = points[a], points[b]
        left0, right0 = first[min(first)], first[max(first)]
        left1, right1 = last[min(last)], last[max(last)]
        area = Polygon([left0, right0, right1, left1])
        if area.covers(CENTER):
            return i, lines
    return None


def find_measurement(z):
    candidates = [name for name in z.namelist() if "/annotation/s1a-iw" in name
                  and "-slc-vv-" in name and name.endswith(".xml")]
    for name in candidates:
        match = burst_index(z.read(name))
        if match is not None:
            suffix = Path(name).stem
            path = name.split("/annotation/")[0] + "/measurement/" + suffix + ".tiff"
            return name, path, match
    raise ValueError("No VV subswath contains Şekeroba")


def write_measurement(remote, item, dest):
    with remote.session.get(remote.url,
                            headers={"Range": measurement_range(remote, item)},
                            stream=True, allow_redirects=False, timeout=(25, 50)) as response:
        if response.status_code != 206 or int(response.headers.get("Content-Length", "0")) != item.compress_size:
            raise RuntimeError(f"ASF measurement read returned HTTP {response.status_code}")
        if item.compress_type not in (0, 8):
            raise ValueError("Unsupported ZIP compression")
        decoder = zlib.decompressobj(-15) if item.compress_type == 8 else None
        crc, n = 0, 0
        with dest.open("wb") as output:
            for block in response.iter_content(chunk_size=1024 * 1024):
                decoded = decoder.decompress(block) if decoder else block
                output.write(decoded)
                crc = zlib.crc32(decoded, crc)
                n += len(decoded)
            if decoder:
                remainder = decoder.flush()
                output.write(remainder)
                crc = zlib.crc32(remainder, crc)
                n += len(remainder)
                if not decoder.eof:
                    raise RuntimeError("ASF ZIP member was truncated")
        if n != item.file_size or crc != item.CRC:
            raise RuntimeError("ASF ZIP member CRC or size mismatch")


def measurement_range(remote, item):
    flags = item.flag_bits
    if flags & 1:
        raise ValueError("Encrypted ZIP member")
    header = remote.get_range(item.header_offset, item.header_offset + 29)
    signature, *_, name_len, extra_len = struct.unpack("<4s5H3I2H", header)
    if signature != b"PK\x03\x04":
        raise ValueError("Unexpected ZIP local header")
    start = item.header_offset + 30 + name_len + extra_len
    return f"bytes={start}-{start + item.compress_size - 1}"


def write_burst_prefix(remote, item, dest, lines):
    if item.compress_type != 8:
        raise ValueError("Expected a deflated Sentinel-1 ZIP member")
    begin, end = measurement_range(remote, item).removeprefix("bytes=").split("-")
    content_range = f"bytes {begin}-{end}/{remote.size}"
    with remote.session.get(remote.url, headers={"Range": f"bytes={begin}-{end}"},
                            stream=True, allow_redirects=False, timeout=(25,50)) as response:
        if response.status_code != 206 or response.headers.get("Content-Range") != content_range:
            raise RuntimeError(f"ASF burst stream returned HTTP {response.status_code}")
        decoder = zlib.decompressobj(-15)
        n = 0
        target = None
        buffer = bytearray()
        with dest.open("wb") as output:
            for block in response.iter_content(chunk_size=512*1024):
                decoded = decoder.decompress(block)
                if target is None:
                    buffer.extend(decoded)
                    if len(buffer) < 512*1024:
                        continue
                    patched, start, target = compact_header(buffer, 2*lines+20)
                    output.write(patched)
                    n = start
                    decoded = buffer[start:]
                    buffer.clear()
                kept = decoded[:target-n]
                output.write(kept)
                n += len(kept)
                if n == target:
                    return
    raise RuntimeError("The radar stream ended before both selected bursts were available")


def download(scene, token, compact=False):
    local = RAW / "slc" / scene["fileName"]
    if local.exists():
        return
    folder = RAW / "slc_vv"
    folder.mkdir(exist_ok=True)
    destination = folder / (local.stem + ".SAFE")
    if destination.is_dir():
        print("Verified subset cached", scene["startTime"][:10], flush=True)
        return
    print("Fetching VV subset", scene["pilot_track"], scene["startTime"][:10], flush=True)
    for attempt in range(2):
        try:
            with tempfile.TemporaryDirectory(prefix="download-", dir=folder) as tmp:
                with requests.Session() as session:
                    remote = RemoteArchive(scene, session, token)
                    with ZipFile(remote) as archive:
                        annotation, image, (burst, lines) = find_measurement(archive)
                        manifest, = [name for name in archive.namelist() if name.endswith("/manifest.safe")]
                        for member in (annotation, manifest):
                            dest = Path(tmp).joinpath(*Path(member).parts[1:])
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            dest.write_bytes(archive.read(member))
                        dest = Path(tmp) / "measurement" / Path(image).name
                        dest.parent.mkdir()
                        item = archive.getinfo(image)
                        if compact and burst == 0:
                            try:
                                write_burst_prefix(remote, item, dest, lines)
                            except (KeyError, ValueError):
                                write_measurement(remote, item, dest)
                        else:
                            write_measurement(remote, item, dest)
                Path(tmp).replace(destination)
            print("Saved VV input" if compact else "CRC-verified", scene["pilot_track"], scene["startTime"][:10], flush=True)
            return
        except requests.RequestException as error:
            if attempt:
                raise RuntimeError(f"ASF transfer failed: {type(error).__name__}") from None
        except RuntimeError:
            if attempt:
                raise
        print("Retrying", scene["startTime"][:10], flush=True)


def main():
    extended = "--extended" in sys.argv
    inventory = RAW / "asf_radar_extended_scenes.geojson" if extended else INVENTORY
    scenes = [f["properties"] for f in json.loads(source_manifest(RAW, inventory.name).read_text())["features"]]
    token = os.environ.get("EDL_TOKEN", "").strip()
    if not token and (filename := os.environ.get("EDL_TOKEN_FILE")):
        token = Path(filename).read_text(encoding="utf-8-sig").strip()
    if not token:
        raise SystemExit("Set EDL_TOKEN or EDL_TOKEN_FILE")
    priority = ["2023-02-10", "2023-01-29", "2023-01-16", "2023-01-04",
                "2022-12-23", "2023-01-17", "2023-01-05", "2022-12-24"]
    if extended:
        pending = sorted(scenes, key=lambda s: s["startTime"], reverse=True)
    else:
        pending = [s for s in scenes if s["startTime"][:10] in priority]
        pending.sort(key=lambda s: priority.index(s["startTime"][:10]))
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda scene: download(scene, token, compact=extended), pending))


if __name__ == "__main__":
    main()
