import platform
from collections import namedtuple

# Apply the same Windows workaround as the successful validation script.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

print("WINDOWS COMPATIBILITY SET", flush=True)

print("IMPORTING NUMPY...", flush=True)
import numpy as np
print("NUMPY IMPORTED", flush=True)

print("IMPORTING PANDAS...", flush=True)
import pandas as pd
print("PANDAS IMPORTED", flush=True)

print("ALL IMPORTS SUCCESSFUL", flush=True)