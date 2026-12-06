"""Records the execution environment before the run. Run with the same Python executable as the analysis."""
import json, os, platform, subprocess, sys, time

def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:
        return f"unavailable: {e}"

import cv2, numpy as np
from threadpoolctl import threadpool_info
from PIL import Image

run = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
image = os.path.join(run, 'input', 'Great_Isaiah_Scroll.jpg')
stat = os.stat(image)
with Image.open(image) as im:
    width, height = im.size
env = dict(
    recorded_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    python=dict(version=sys.version, executable=sys.executable),
    operating_system=dict(pretty_name=sh("grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '\"'"),
                          kernel=platform.release(), architecture=platform.machine()),
    cpu=dict(model=sh("lscpu | grep 'Model name' | sed 's/.*: *//'"), logical_cpus=os.cpu_count(),
             physical_cores=sh("lscpu -p=CORE,SOCKET | grep -v '^#' | sort -u | wc -l"),
             sockets=sh("lscpu | grep 'Socket(s)' | sed 's/.*: *//'")),
    memory=dict(total=sh("grep MemTotal /proc/meminfo | sed 's/MemTotal: *//'")),
    numerical_backend=dict(threadpools_before_run=threadpool_info(),
                           numpy_config=sh(f"{sys.executable} -c 'import numpy; numpy.show_config()'")),
    thread_settings={k: os.environ.get(k, 'unset') for k in
                     ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS')},
    opencv=dict(threads=cv2.getNumThreads(), opencl_available=cv2.ocl.haveOpenCL(), opencl_in_use=cv2.ocl.useOpenCL(),
                cuda_devices=cv2.cuda.getCudaEnabledDeviceCount() if hasattr(cv2, 'cuda') else 0,
                build_cuda_lines=[l.strip() for l in cv2.getBuildInformation().splitlines() if 'CUDA' in l or 'OpenCL' in l]),
    execution_conditions=dict(virtualisation=sh("systemd-detect-virt") or 'none', container=os.path.exists('/.dockerenv'),
                              load_average_1_5_15_min=os.getloadavg(),
                              top_processes_by_cpu=sh("ps -eo pcpu,comm --sort=-pcpu | head -6")),
    gpu=dict(nvidia_smi=sh("nvidia-smi --query-gpu=name --format=csv,noheader") or 'no nvidia-smi output',
             note="GPU presence is inventory only. The three scripts import numpy, opencv, pandas, scipy, scikit-image, "
                  "scikit-learn, matplotlib and seaborn, and pass numpy arrays (not cv2.UMat) to OpenCV, so no call "
                  "takes an OpenCL or CUDA path."),
    source_image=dict(filename=os.path.basename(image), bytes=stat.st_size, width=width, height=height,
                      sha256=sh(f"sha256sum '{image}' | cut -d' ' -f1"),
                      source_url="https://upload.wikimedia.org/wikipedia/commons/3/31/Great_Isaiah_Scroll.jpg",
                      description_url="https://commons.wikimedia.org/wiki/File:Great_Isaiah_Scroll.jpg",
                      acquisition="Original download date not recorded. The local file used here has modification time "
                                  + time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(stat.st_mtime))
                                  + " (UTC), preserved when it was copied into input/. Not re-downloaded for this run."),
)
json.dump(env, open(os.path.join(run, 'evidence', 'environment.json'), 'w'), indent=1, default=str)
open(os.path.join(run, 'evidence', 'pip_freeze.txt'), 'w').write(sh(f"{sys.executable} -m pip freeze"))
print(json.dumps({k: env[k] for k in ('python', 'operating_system', 'cpu', 'memory', 'thread_settings', 'opencv', 'execution_conditions', 'source_image')}, indent=1, default=str))
print('BLAS pools:', [(p['internal_api'], p['num_threads']) for p in env['numerical_backend']['threadpools_before_run']])
