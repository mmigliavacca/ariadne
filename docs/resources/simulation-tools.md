# Electromagnetic simulation tools

Acquired on 2026-12-24 for [rock-model-001](../experiments/rock-model-001.md). Nothing of them is copied in this repository.

| Tool | Version | Source | License | Used for |
|---|---|---|---|---|
| openEMS | 0.37.0.post1.dev1, commit `234dbb6` of openEMS, `4f37125` of CSXCAD, `4b9c845` of fparser | [openEMS-Project](https://github.com/thliebig/openEMS-Project), commit `dc75b9e` | GPLv3 (openEMS), LGPLv3 (CSXCAD, fparser) | Full-wave simulation: solves Maxwell's equations on a grid, in time |
| Sionna RT | 2.2.1, with Mitsuba 3.9.1 and Dr.Jit 1.5.0 | [PyPI](https://pypi.org/project/sionna-rt/), [technical report](https://arxiv.org/pdf/2504.21719) | Apache 2.0 (Sionna RT) | Ray tracing in a 3D geometry |
| PyNEC | 2.4.1 | [PyPI](https://pypi.org/project/PyNEC/) | GPL-3.0-only | Wire antennas (NEC-2), acquired on 2026-12-25 for [two-antennas-001](../experiments/two-antennas-001.md). Installs with `simulation/requirements-antennas.txt` |

## Installing them

Ubuntu 24.04, Python 3.13, no graphics card. Two separate Python environments. The `openEMS` package on PyPI is an empty placeholder, so openEMS is built from source, in about one minute on 4 cores.

```
apt-get install build-essential cmake git libhdf5-dev libvtk9-dev libboost-all-dev libcgal-dev libtinyxml-dev
git clone --recursive https://github.com/thliebig/openEMS-Project.git && cd openEMS-Project
git checkout dc75b9eb13d82b5acb95c2c71a68cbba84ba9970 && git submodule update --init --recursive
./update_openEMS.sh --disable-GUI /opt/openEMS
python3 -m venv /opt/ve && /opt/ve/bin/pip install -r REPOSITORY/simulation/requirements-fullwave.txt
export OPENEMS_INSTALL_PATH=/opt/openEMS CSXCAD_INSTALL_PATH=/opt/openEMS LD_LIBRARY_PATH=/opt/openEMS/lib
(cd CSXCAD/python && /opt/ve/bin/pip install . --no-build-isolation)
(cd openEMS/python && /opt/ve/bin/pip install . --no-build-isolation)

python3 -m venv /opt/vs && /opt/vs/bin/pip install sionna-rt==2.2.1
```

## Lessons

* **openEMS: read its warnings.** A voxel file without the attribute `Version` is left out of the model with only a line of text, and the simulation goes on without the rock.
* **openEMS: speed.** 550 to 700 million cells per second on 4 cores for a thin model, 250 to 300 for a complete tunnel. A complete tunnel section 14 m long at 869.5 MHz takes 4 to 10 minutes. At 2.44 GHz it needs more memory than the 15 GB available, so only facing walls were simulated there.
* **Sionna RT: keep the antennas off the axis.** With both antennas exactly in the centre, rays that hit two walls in the same point are lost and the result is wrong by up to 9 dB.
* **Sionna RT: allow enough bounces.** At 869.5 MHz, 20 bounces are enough up to about 150 m in a tunnel 1.5 m × 2.0 m, but at 300 m they give 84 dB instead of 113 dB.
