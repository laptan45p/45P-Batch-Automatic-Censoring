"""Optional SAM 2.1 support. Network access is restricted to explicit setup."""
from pathlib import Path
from functools import lru_cache

MODELS = {
    "Tiny": ("tiny", "t"),
    "Small": ("small", "s"),
    "Base+": ("base_plus", "b+"),
    "Large": ("large", "l"),
}


def paths(size):
    if size not in MODELS:
        raise ValueError("SAM 2.1モデルの種類が不正です。")
    name, suffix = MODELS[size]
    file = Path(__file__).resolve().parent / "models" / f"sam2.1_hiera_{name}.pt"
    return file, f"configs/sam2.1/sam2.1_hiera_{suffix}.yaml"


def check(size, device):
    file, config = paths(size)
    if not file.is_file():
        raise ValueError(f"{file.name} がありません。install_sam2.bat で {size} を導入してください。")
    try:
        import torch
        from sam2.build_sam import build_sam2
        from sam2.sam2_image_predictor import SAM2ImagePredictor
    except (ImportError, RuntimeError, OSError) as exc:
        raise RuntimeError(f"install_sam2.bat でSAM 2.1を導入してください。{exc}") from exc
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDAを利用できません。CPUを選択するかCUDA版PyTorchを導入してください。")
    return file, config


@lru_cache(maxsize=1)
def _load(file, config, device):
    from sam2.build_sam import build_sam2
    return build_sam2(config, str(file), device=device)


def predictor(size, device):
    file, config = check(size, device)
    from sam2.sam2_image_predictor import SAM2ImagePredictor
    return SAM2ImagePredictor(_load(file, config, device))


SHA256 = {
    "Tiny": "7402e0d864fa82708a20fbd15bc84245c2f26dff0eb43a4b5b93452deb34be69",
    "Small": "6d1aa6f30de5c92224f8172114de081d104bbd23dd9dc5c58996f0cad5dc4d38",
    "Base+": "a2345aede8715ab1d5d31b4a509fb160c5a4af1970f199d9054ccfb746c004c5",
    "Large": "2647878d5dfa5098f2f8649825738a9345572bae2d4350a2468587ece47dd318",
}


def verify(file, size):
    import hashlib
    digest = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != SHA256[size]:
        raise IOError(f"SHA256 mismatch: {file}. Move the file away and retry.")


def download(size):
    import shutil
    from urllib.request import urlopen
    file, _ = paths(size)
    if file.is_file():
        verify(file, size)
        return file
    file.parent.mkdir(exist_ok=True)
    tmp = file.with_suffix(".pt.part")
    url = "https://dl.fbaipublicfiles.com/segment_anything_2/092824/" + file.name
    print("Downloading", file.name, flush=True)
    try:
        with urlopen(url, timeout=120) as response, tmp.open("wb") as out:
            shutil.copyfileobj(response, out)
            length = response.headers.get("Content-Length")
            if out.tell() < 100_000_000 or (length and out.tell() != int(length)):
                raise IOError("Incomplete download")
        verify(tmp, size)
        tmp.replace(file)
    finally:
        tmp.unlink(missing_ok=True)
    return file


if __name__ == "__main__":
    import sys
    size = list(MODELS)[int(sys.argv[1]) - 1]
    download(size)
    predictor(size, sys.argv[2])
    print("SAM 2.1 ready:", size, sys.argv[2])
