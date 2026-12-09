import hashlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import urllib.parse
import urllib.request
import zipfile


class PackageManager:
    MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
    MAX_EXTRACTED_BYTES = 100 * 1024 * 1024
    MAX_FILE_BYTES = 20 * 1024 * 1024
    MAX_ARCHIVE_FILES = 10000

    def __init__(self, libs_dir):
        self.libs_dir = os.path.abspath(libs_dir)
        os.makedirs(self.libs_dir, exist_ok=True)
        if self.libs_dir not in sys.path:
            sys.path.insert(0, self.libs_dir)

    def search(self, name):
        name = name.strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise ValueError("Enter a valid PyPI package name")
        url = "https://pypi.org/pypi/" + urllib.parse.quote(name) + "/json"
        request = urllib.request.Request(url, headers={"User-Agent": "PyNeonIDE/1.0"})
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read(2 * 1024 * 1024).decode("utf-8"))
        info = data["info"]
        return {
            "name": info["name"],
            "version": info["version"],
            "summary": info.get("summary", ""),
            "description": info.get("description", "")[:5000],
        }

    def _download(self, url, expected_sha256):
        if not url.startswith("https://"):
            raise ValueError("Package downloads must use HTTPS")
        request = urllib.request.Request(url, headers={"User-Agent": "PyNeonIDE/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            content = response.read(self.MAX_ARCHIVE_BYTES + 1)
        if len(content) > self.MAX_ARCHIVE_BYTES:
            raise ValueError("Package archive exceeds the 50 MB download limit")
        actual = hashlib.sha256(content).hexdigest()
        if not expected_sha256 or actual.lower() != expected_sha256.lower():
            raise ValueError("Package SHA-256 verification failed")
        return content

    def install(self, name):
        info = self.search(name)
        url = (
            "https://pypi.org/pypi/"
            + urllib.parse.quote(info["name"])
            + "/"
            + urllib.parse.quote(info["version"])
            + "/json"
        )
        with urllib.request.urlopen(url, timeout=20) as response:
            data = json.loads(response.read(2 * 1024 * 1024).decode("utf-8"))

        wheels = [
            item for item in data["urls"]
            if item["packagetype"] == "bdist_wheel"
            and item["filename"].endswith("none-any.whl")
        ]
        if wheels:
            package = wheels[0]
            content = self._download(package["url"], package.get("digests", {}).get("sha256"))
            self._extract_wheel(content)
            return info["name"] + " " + info["version"] + " installed"

        sources = [
            item for item in data["urls"]
            if item["filename"].endswith((".tar.gz", ".tgz"))
        ]
        if not sources:
            raise RuntimeError("No pure-Python wheel or source archive found")
        package = sources[0]
        content = self._download(package["url"], package.get("digests", {}).get("sha256"))
        self._extract_tar(content)
        return info["name"] + " source unpacked; native build steps are not supported on-device"

    def _safe_path(self, name):
        if not isinstance(name, str) or not name or "\x00" in name:
            raise ValueError("Unsafe archive path")
        normalized = os.path.normpath(name)
        if os.path.isabs(normalized) or normalized == os.pardir or normalized.startswith(os.pardir + os.sep):
            raise ValueError("Unsafe archive path")
        target = os.path.abspath(os.path.join(self.libs_dir, normalized))
        if os.path.commonpath([self.libs_dir, target]) != self.libs_dir:
            raise ValueError("Unsafe archive path")
        return target

    def _extract_wheel(self, content):
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            members = archive.infolist()
            if len(members) > self.MAX_ARCHIVE_FILES:
                raise ValueError("Package contains too many files")
            total = 0
            for member in members:
                if member.is_dir() or ".dist-info/" in member.filename:
                    continue
                mode = member.external_attr >> 16
                if (mode & 0o170000) == 0o120000:
                    raise ValueError("Symbolic links are not allowed in packages")
                if member.file_size > self.MAX_FILE_BYTES:
                    raise ValueError("Package contains an oversized file")
                total += member.file_size
                if total > self.MAX_EXTRACTED_BYTES:
                    raise ValueError("Package exceeds the 100 MB extraction limit")
                target = self._safe_path(member.filename)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with archive.open(member) as source, open(target, "wb") as destination:
                    shutil.copyfileobj(source, destination)

    def _extract_tar(self, content):
        with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
            members = archive.getmembers()
            if len(members) > self.MAX_ARCHIVE_FILES:
                raise ValueError("Package contains too many files")
            total = 0
            for member in members:
                parts = member.name.split("/", 1)
                if len(parts) != 2:
                    continue
                relative = parts[1]
                if not (relative.endswith(".py") or ".py/" in relative):
                    continue
                if not member.isfile():
                    continue
                if member.size > self.MAX_FILE_BYTES:
                    raise ValueError("Package contains an oversized file")
                total += member.size
                if total > self.MAX_EXTRACTED_BYTES:
                    raise ValueError("Package exceeds the 100 MB extraction limit")
                target = self._safe_path(relative)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                source = archive.extractfile(member)
                if source:
                    with source, open(target, "wb") as destination:
                        shutil.copyfileobj(source, destination)

    def installed(self):
        result = ["tkinter (Kivy compatibility adapter)"]
        for entry in sorted(os.listdir(self.libs_dir)):
            if entry.endswith(".dist-info"):
                result.append(entry[:-10])
            elif entry.endswith(".py"):
                result.append(entry[:-3])
            elif os.path.isdir(os.path.join(self.libs_dir, entry)) and entry != "__pycache__":
                result.append(entry)
        return result

    def remove(self, package):
        key = re.sub(r"[-_.]+", "-", package).lower()
        removed = []
        for entry in os.listdir(self.libs_dir):
            normalized = re.sub(r"[-_.]+", "-", entry).lower()
            if normalized == key or normalized.startswith(key + "."):
                path = os.path.join(self.libs_dir, entry)
                shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
                removed.append(entry)
        return removed
