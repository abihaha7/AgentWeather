import platform
from collections import namedtuple

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

print("WINDOWS WORKAROUND APPLIED", flush=True)

import h5py

print("H5PY IMPORTED SUCCESSFULLY", flush=True)