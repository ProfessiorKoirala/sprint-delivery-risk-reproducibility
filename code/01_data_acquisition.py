"""01_data_acquisition.py
Downloads the official TAWOS v1.1 dump from the UCL Research Data Repository (figshare),
verifies its MD5 against the repository-published checksum, and documents how it was loaded.

Executed on 2026-12-16 in this project. The raw zip is kept unmodified in data/raw/.
Loading (run once, outside Python):
    sed 's/utf8mb4_0900_ai_ci/utf8mb4_unicode_ci/g' TAWOS.sql | mysql TAWOS
The sed substitution only renames a MySQL-8-only collation so the dump loads in MariaDB 10.11;
it changes no data values.
"""
import hashlib, json, os, sys, urllib.request

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
ARTICLE_API = "https://api.figshare.com/v2/articles/21308124"
FILE_URL = "https://ndownloader.figshare.com/files/37806375"
EXPECTED_MD5 = "e9c5ecc7649d55f0cf2fb4efb5664494"


def md5(path, chunk=1 << 20):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def main():
    os.makedirs(RAW, exist_ok=True)
    target = os.path.join(RAW, "TAWOS.sql.zip")
    if not os.path.exists(target):
        urllib.request.urlretrieve(FILE_URL, target)
    digest = md5(target)
    meta = {"source_doi": "10.5522/04/21308124", "file_url": FILE_URL,
            "expected_md5": EXPECTED_MD5, "observed_md5": digest,
            "size_bytes": os.path.getsize(target), "access_date": "2026-12-16",
            "licence": "Apache-2.0 (per TAWOS repository Licence.txt)"}
    with open(os.path.join(RAW, "acquisition_record.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2))
    if digest != EXPECTED_MD5:
        sys.exit("MD5 mismatch")


if __name__ == "__main__":
    main()
