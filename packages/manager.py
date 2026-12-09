import json, os, re, shutil, sys, tarfile, urllib.parse, urllib.request, zipfile

class PackageManager:
    def __init__(self, libs_dir):
        self.libs_dir = os.path.abspath(libs_dir)
        os.makedirs(self.libs_dir, exist_ok=True)
        if self.libs_dir not in sys.path: sys.path.insert(0, self.libs_dir)

    def search(self, name):
        name = name.strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name): raise ValueError("Enter a valid PyPI package name")
        url = "https://pypi.org/pypi/" + urllib.parse.quote(name) + "/json"
        request = urllib.request.Request(url, headers={"User-Agent":"PyNeonIDE/1.0"})
        with urllib.request.urlopen(request, timeout=15) as response: data=json.loads(response.read().decode())
        info=data["info"]
        return {"name":info["name"],"version":info["version"],"summary":info.get("summary",""),"description":info.get("description","")[:5000]}

    def install(self, name):
        info=self.search(name)
        url="https://pypi.org/pypi/"+urllib.parse.quote(info["name"])+"/"+urllib.parse.quote(info["version"])+"/json"
        with urllib.request.urlopen(url,timeout=20) as response: data=json.loads(response.read().decode())
        wheels=[x for x in data["urls"] if x["packagetype"]=="bdist_wheel" and x["filename"].endswith("none-any.whl")]
        if wheels:
            with urllib.request.urlopen(wheels[0]["url"],timeout=30) as response: self._extract_wheel(response.read())
            return info["name"]+" "+info["version"]+" installed"
        sources=[x for x in data["urls"] if x["filename"].endswith((".tar.gz",".tgz"))]
        if not sources: raise RuntimeError("No pure-Python wheel or source archive found")
        with urllib.request.urlopen(sources[0]["url"],timeout=30) as response: self._extract_tar(response.read())
        return info["name"]+" source unpacked; native build steps are not supported on-device"

    def _safe_path(self,name):
        target=os.path.abspath(os.path.join(self.libs_dir,name))
        if os.path.commonpath([self.libs_dir,target])!=self.libs_dir: raise ValueError("Unsafe archive path")
        return target

    def _extract_wheel(self,content):
        import io
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            for member in archive.infolist():
                if member.is_dir() or ".dist-info/" in member.filename: continue
                target=self._safe_path(member.filename)
                os.makedirs(os.path.dirname(target),exist_ok=True)
                with archive.open(member) as src, open(target,"wb") as dst: shutil.copyfileobj(src,dst)

    def _extract_tar(self,content):
        import io
        with tarfile.open(fileobj=io.BytesIO(content),mode="r:gz") as archive:
            for member in archive.getmembers():
                parts=member.name.split("/",1)
                if len(parts)!=2 or not (parts[1].endswith(".py") or ".py/" in parts[1]): continue
                target=self._safe_path(parts[1])
                if member.isfile():
                    os.makedirs(os.path.dirname(target),exist_ok=True)
                    src=archive.extractfile(member)
                    if src:
                        with src,open(target,"wb") as dst: shutil.copyfileobj(src,dst)

    def installed(self):
        result=["tkinter (Kivy compatibility adapter)"]
        for entry in sorted(os.listdir(self.libs_dir)):
            if entry.endswith(".dist-info"): result.append(entry[:-10])
            elif entry.endswith(".py"): result.append(entry[:-3])
            elif os.path.isdir(os.path.join(self.libs_dir,entry)) and entry!="__pycache__": result.append(entry)
        return result

    def remove(self,package):
        key=re.sub(r"[-_.]+","-",package).lower()
        removed=[]
        for entry in os.listdir(self.libs_dir):
            normalized=re.sub(r"[-_.]+","-",entry).lower()
            if normalized==key or normalized.startswith(key+"."):
                path=os.path.join(self.libs_dir,entry)
                shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
                removed.append(entry)
        return removed
