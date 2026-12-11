"""Download the official report used for the bundled observations."""
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
import subprocess

URL = 'https://ihmcl.co.in/wp-content/uploads/2026/11/VC-wise-ETC-Data-Oct-2026.pdf'
EXPECTED_SHA256 = '5ea40ea128f1b57a3d712b58ff376d724309f97301a9072c141db7da594836f1'
DESTINATION = Path(__file__).resolve().parents[1] / "reference-downloads" / 'ihmcl-fastag-2026-10.pdf'


def main():
    DESTINATION.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=DESTINATION.parent, delete=False) as output:
        temporary = Path(output.name)
    try:
        subprocess.run(
            ["curl", "--fail", "--location", "--silent", "--show-error", "--max-time",
             "60", "--output", str(temporary), URL], check=True
        )
        with temporary.open("rb") as downloaded:
            digest = sha256()
            for chunk in iter(lambda: downloaded.read(65536), b""):
                digest.update(chunk)
        if digest.hexdigest() != EXPECTED_SHA256:
            raise ValueError("Report differs from the source used for the bundled observations.")
        temporary.replace(DESTINATION)
    finally:
        temporary.unlink(missing_ok=True)
    print(DESTINATION)


if __name__ == "__main__":
    main()
