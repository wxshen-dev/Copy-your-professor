"""Install the published 3D-Speaker English ONNX model with a pinned digest."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

NAME = "3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx"
URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/" + NAME
SHA256 = "98daf9bcf1c8abf3db374fec4c27a5eda7c58705bb3f180d057b085a72a88bb5"
ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "data/models" / NAME


def main() -> None:
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    if TARGET.is_file() and sha256(TARGET.read_bytes()).hexdigest() == SHA256:
        print(f"Verified {TARGET}")
        return
    temporary = TARGET.with_suffix(".download")
    try:
        with urlopen(URL, timeout=60) as response, temporary.open("wb") as output:
            while block := response.read(1024 * 1024):
                output.write(block)
        if sha256(temporary.read_bytes()).hexdigest() != SHA256:
            raise ValueError("Downloaded speaker model failed SHA-256 verification")
        temporary.replace(TARGET)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Verified {TARGET}")


if __name__ == "__main__":
    main()
