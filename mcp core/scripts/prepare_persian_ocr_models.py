"""Build-time model materialization only. Never invoked by the OCR tool."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

MODELS = {
    "ketab-v10.onnx": ("https://huggingface.co/iw4p/ketab-ocr/resolve/67e26de5d6ea65672b17e1538a9c0a13e2c14c34/models/v10.onnx", "98208e30cc78d10baa4db833f6152904b70ff36d9690fb96dc310ae23e15d144", 23339550),
    "parisa-fa-0.2.onnx": ("https://huggingface.co/givia/ParisaOCR/resolve/0dbd509ce3c737006a4e5ba7ded1752abfb46af2/parisaocr-fa-0.2.onnx", "a0d39efdbd6c845c46dec9974014eeaae78605ebe4de2435364e458437c0bee5", 6125748),
    "pp-ocrv5-mobile-det.onnx": ("https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/e6f4fa85f00e168c862bc462aebca69eef9b3d3d/inference.onnx", "a431985659dc921974177a95adcfbb90fd9e51989a5e04d70d0b75f597b6e61d", 4826518),
}


def prepare(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    for name, (url, digest, size) in MODELS.items():
        path = root / name
        if path.is_symlink():
            raise RuntimeError("model path is a symlink")
        if path.exists():
            data = path.read_bytes()
        else:
            with urlopen(url, timeout=120) as response:
                if not response.url.startswith("https://"):
                    raise RuntimeError("model download was not HTTPS")
                data = response.read(size + 1)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError("model integrity failure: " + name)
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
        print(name, digest, size, flush=True)
    return root


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: prepare_persian_ocr_models.py MODEL_DIRECTORY")
    prepare(sys.argv[1])
