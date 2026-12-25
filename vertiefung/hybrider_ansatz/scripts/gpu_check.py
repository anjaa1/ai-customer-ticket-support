"""
Checks which accelerator PyTorch can use: NVIDIA/AMD (cuda, incl. ROCm), Apple Silicon (mps) or CPU only.

    python scripts/gpu_check.py
"""
import platform
import sys
import time

print(f"Python {sys.version.split()[0]} on {platform.platform()}")
try:
    import torch
except ImportError:
    sys.exit("PyTorch is not installed. macOS: uv sync --extra embed | Windows+AMD: see docs/REBUILD_windows.md, step 6.")

print(f"PyTorch {torch.__version__} | HIP/ROCm: {getattr(torch.version, 'hip', None)}")
if torch.cuda.is_available():
    dev = "cuda"
    print(f"GPU: {torch.cuda.get_device_name(0)} | "
          f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
    dev = "mps"
    print("GPU: Apple Silicon via Metal (mps); memory is shared with the system RAM")
else:
    sys.exit("No GPU available -> PyTorch runs on CPU (fine for the baselines, slow for embeddings).")


def sync(device):
    if device == "cuda":
        torch.cuda.synchronize()
    elif device == "mps":
        torch.mps.synchronize()


def bench(device, n=4096, reps=10):
    a = torch.randn(n, n, device=device)
    b = torch.randn(n, n, device=device)
    (a @ b).sum().item()  # warm-up
    sync(device)
    t = time.perf_counter()
    for _ in range(reps):
        a @ b
    sync(device)
    return 2 * n ** 3 / ((time.perf_counter() - t) / reps) / 1e12


print(f"CPU matmul: {bench('cpu', reps=3):.2f} TFLOPS")
print(f"GPU matmul: {bench(dev):.2f} TFLOPS (fp32)")
print(f"OK - {dev} is usable for embeddings" + (" and fine-tuning." if dev == "cuda" else "."))
