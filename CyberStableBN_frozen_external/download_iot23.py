"""Download only labeled connection metadata (no binaries or PCAPs). Python 3 standard library."""
from pathlib import Path
import urllib.request, hashlib, json, zipfile
from tempfile import TemporaryDirectory
URLS = {'CTU-Honeypot-Capture-4-1': 'https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-Honeypot-Capture-4-1/bro/conn.log.labeled', 'CTU-Honeypot-Capture-5-1': 'https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-Honeypot-Capture-5-1/bro/conn.log.labeled', 'CTU-IoT-Malware-Capture-8-1': 'https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-IoT-Malware-Capture-8-1/bro/conn.log.labeled', 'CTU-IoT-Malware-Capture-20-1': 'https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-IoT-Malware-Capture-20-1/bro/conn.log.labeled', 'CTU-IoT-Malware-Capture-34-1': 'https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-IoT-Malware-Capture-34-1/bro/conn.log.labeled', 'CTU-IoT-Malware-Capture-42-1': 'https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-IoT-Malware-Capture-42-1/bro/conn.log.labeled'}
def main():
    output=Path(__file__).resolve().with_name("IoT23_six_labeled_captures.zip")
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp); manifest=[]
        for capture,url in URLS.items():
            dest=tmp/(capture+".conn.log.labeled")
            req=urllib.request.Request(url,headers={"User-Agent":"AcademicResearch-FlowMetadata/1.0"})
            with urllib.request.urlopen(req,timeout=90) as r, dest.open("wb") as f:
                while True:
                    b=r.read(1024*1024)
                    if not b: break
                    f.write(b)
            raw=dest.read_bytes()
            if b"#fields" not in raw or b"orig_pkts" not in raw or b"resp_pkts" not in raw or b"label" not in raw:
                raise ValueError(f"{capture}: unexpected format")
            manifest.append(dict(capture=capture,url=url,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),file=dest.name))
            print(capture,len(raw),"bytes",flush=True)
        with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for m in manifest:z.write(tmp/m["file"],m["file"])
            z.writestr("manifest.json",json.dumps(manifest,indent=2))
    print("Created:",output)
if __name__=="__main__":main()
