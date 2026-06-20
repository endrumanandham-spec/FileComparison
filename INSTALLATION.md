# Installation & Setup Guide

## System Requirements

- **Python**: 3.7 or higher
- **OS**: Windows, Linux, or macOS
- **RAM**: 4GB minimum (8GB recommended)
- **GPU** (Optional): NVIDIA GPU with CUDA 12.x support
- **Disk Space**: ~500MB for dependencies

## Step-by-Step Installation

### 1. Navigate to Project Directory
```bash
cd c:\ANANDH\Python\FileComparison
```

### 2. Create Virtual Environment (Recommended)

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Upgrade pip
```bash
pip install --upgrade pip setuptools wheel
```

### 4. Install Dependencies

**For CPU-only (works everywhere):**
```bash
pip install -r requirements.txt --no-deps cupy-cuda12x 2>/dev/null || true
# This installs all dependencies except CuPy
# If CuPy install fails, tool still works with CPU
```

**For GPU Support (NVIDIA):**

First verify CUDA is installed:
```bash
# Windows
nvidia-smi

# Linux
nvidia-smi

# macOS
# NVIDIA support limited on macOS
```

Then install with GPU support:
```bash
pip install -r requirements.txt
# CuPy will be installed automatically for GPU support
```

**For CPU-only with explicit skip:**
```bash
pip install -r requirements.txt --ignore-installed cupy-cuda12x
```

### 5. Verify Installation

**Quick Test:**
```bash
python -c "from src.core.comparison_engine import ComparisonEngine; print('✓ Core module loaded')"
python -c "from src.ui.main_window import MainWindow; print('✓ UI module loaded')"
```

**Test GPU Detection:**
```python
python -c "from src.gpu.cuda_utils import is_gpu_available; print(f'GPU Available: {is_gpu_available()}')"
```

### 6. Launch Application

**GUI Mode (Recommended):**
```bash
python -m src.main
```

**Python Interactive:**
```python
python
>>> from src.core.comparison_engine import ComparisonEngine
>>> from src.utils.file_loader import FileLoader
>>> print("Ready to use!")
```

---

## Dependency Breakdown

### Core Dependencies
| Package | Version | Purpose |
|---------|---------|---------|
| PyQt5 | 5.15.9 | GUI framework |
| pandas | 2.1.0 | Data manipulation |
| numpy | 1.24.3 | Array operations |
| openpyxl | 3.1.2 | Excel I/O |

### GPU Dependencies (Optional)
| Package | Version | Purpose |
|---------|---------|---------|
| cupy-cuda12x | 13.2.0 | GPU arrays |
| numba | 0.58.1 | JIT compilation |

### Optional Dependencies
| Package | Version | Purpose |
|---------|---------|---------|
| pytest | 7.4.0 | Testing |
| psutil | 5.9.5 | Performance monitoring |

---

## Troubleshooting Installation

### Issue: "ModuleNotFoundError: No module named 'PyQt5'"

**Solution:**
```bash
pip install --upgrade PyQt5==5.15.9
```

### Issue: "CuPy installation fails"

**Solution**: This is normal and expected on non-NVIDIA systems. Tool will use CPU-only mode:
```bash
# Continue without CuPy - all features work, just slower
pip install pandas numpy openpyxl
```

### Issue: "NVIDIA GPU not detected"

**Solution**: Check CUDA installation:
```bash
nvidia-smi  # Should show GPU info

# If not found, install CUDA 12.x from:
# https://developer.nvidia.com/cuda-12-x-download
```

### Issue: "Permission denied"

**Solution**: Use `--user` flag:
```bash
pip install --user -r requirements.txt
```

### Issue: "pip command not found"

**Solution**: Use Python module syntax:
```bash
python -m pip install -r requirements.txt
```

---

## Verification Checklist

- [ ] Python version: `python --version` (shows 3.7+)
- [ ] Virtual environment activated (shows `(venv)` in prompt)
- [ ] Requirements installed: `pip list | grep PyQt5`
- [ ] GPU detected (optional): `nvidia-smi` works
- [ ] Application launches: `python -m src.main` opens GUI
- [ ] Core modules load: `python -c "from src.core import *"`

---

## Configuration After Installation

### Recommended Settings

Edit `src/config.py`:

```python
# For fast prototyping (smaller datasets)
GPU_ROW_THRESHOLD = 50_000  # Lower threshold for more GPU usage

# For large files
MAX_FILE_SIZE_MB = 2000      # Increase if you have >1GB files
GPU_CHUNK_SIZE = 1_000_000   # Larger chunks if GPU memory abundant

# For production use
LOG_LEVEL = "INFO"           # Less verbose logging
```

### Optional: Add to PATH

**Windows (PowerShell):**
```powershell
$env:PYTHONPATH += ";c:\ANANDH\Python\FileComparison"
```

**Linux/macOS (Bash):**
```bash
export PYTHONPATH="${PYTHONPATH}:/path/to/FileComparison"
```

---

## Running Tests

### Run All Tests
```bash
pytest tests/test_basic.py -v
```

### Run Specific Test
```bash
pytest tests/test_basic.py::TestComparisonEngine::test_cell_wise_comparison -v
```

### Run with Coverage
```bash
pytest tests/test_basic.py --cov=src --cov-report=html
```

---

## Upgrading Dependencies

### Check for Updates
```bash
pip list --outdated
```

### Update Specific Package
```bash
pip install --upgrade PyQt5
```

### Update All
```bash
pip install --upgrade -r requirements.txt
```

---

## Uninstallation

### Remove Virtual Environment

**Windows:**
```bash
rmdir /s venv
```

**Linux/macOS:**
```bash
rm -rf venv
```

### Remove Installation
```bash
pip uninstall -r requirements.txt -y
```

---

## Advanced Setup

### GPU Setup (Detailed)

**1. Install CUDA Toolkit 12.x:**
   - Download: https://developer.nvidia.com/cuda-12-2-0-download-archive
   - Add CUDA to PATH

**2. Install cuDNN (Optional but recommended):**
   - Download: https://developer.nvidia.com/cudnn
   - Extract to CUDA directory

**3. Verify Setup:**
```bash
nvcc --version  # Should show CUDA version
```

**4. Install CuPy:**
```bash
pip install cupy-cuda12x
```

### Docker Setup (Optional)

**Dockerfile example:**
```dockerfile
FROM nvidia/cuda:12.2-runtime-ubuntu22.04

WORKDIR /app
COPY requirements.txt .
RUN apt-get update && apt-get install -y python3.11 python3.11-dev
RUN python3.11 -m pip install -r requirements.txt

COPY . .
CMD ["python3.11", "-m", "src.main"]
```

**Build and run:**
```bash
docker build -t file-comparison .
docker run --gpus all -it file-comparison
```

---

## Environment Variables

### Optional Configuration via Environment

```bash
# Set logging level
export LOGLEVEL=DEBUG

# Set PyQt5 style
export QT_STYLE_OVERRIDE=Fusion

# CUDA settings
export CUDA_VISIBLE_DEVICES=0  # Use GPU 0

# Python optimization
export PYTHONOPTIMIZE=2
```

---

## Getting Help

### Check Installation
```bash
python -m src.main --version
python -m src.main --help
```

### View Logs
```bash
cat file_comparison.log  # Linux/macOS
type file_comparison.log  # Windows
```

### Check GPU Info
```python
from src.gpu import cuda_utils
print(cuda_utils.get_gpu_info())
```

---

## Next Steps

1. ✅ **Verify Installation**: Run tests with `pytest tests/test_basic.py -v`
2. 📖 **Read Documentation**: Open `README.md` and `QUICKSTART.md`
3. 🚀 **Launch Application**: Run `python -m src.main`
4. 📊 **Create Test Files**: Use sample CSV files from documentation
5. 🔧 **Customize**: Edit `src/config.py` for your needs

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `python -m src.main` | Launch GUI |
| `pytest tests/` | Run tests |
| `python -c "..."` | Quick test |
| `nvidia-smi` | Check GPU |
| `pip list` | View packages |

---

**Installation complete!** 🎉 Start by running `python -m src.main`
