from Rockets.utils import parse_sf_params
from pathlib import Path
import numpy as np


def from_screenshots(path, patt = "*"):
    if not isinstance(path, Path):
        path = Path(path)
    paths = list(path.glob(patt +".png"))
    files = [{"file":
                {"path": p.resolve().as_posix(), 
                 "name": p.name, 
                 "stem": p.stem},
              "SFparams": parse_sf_params(p.stem)
                } for p in paths] 
    return files


case1 = dict(
    m = int(4),
    a = 0.4,
    b = 0.4,
    n_1 = 2.585,
    n_2 = 9.281,
    n_3 = 9.281
)

case2 = dict(
    m = int(7),
    a = 0.3,
    b = 0.3,
    n_1 = 2.585,
    n_2 = 1.281,
    n_3 = 1.281
)

case3 = {'m': 5,
 'a': 0.325,
 'b': 0.325,
 'n_1': 7.223,
 'n_2': 13.575,
 'n_3': 13.575}


def from_consts():
    boop = [case1, case2, case3]
    boop = [{"SFparams": c, "file": "from_consts"} for c in boop]
    return boop


n_1 = np.round(np.arange(-2.59,2.99, .845),2)
n_2 = np.round(np.arange(-2.59,2.99, .845),2)[2:-3]
n_3 = np.round(np.arange(-2.59,2.99, .802),2)[3:-1]


def grid_from_ranges(s = "Lagrangian"):

    """_summary_
        s:  any["Lagrangian","FemSim"]
    """
    Grid = {
       "config.simulation.Class": [s],
     #  "config.SFparams.n_1": n_1,
       "config.SFparams.n_2": n_2,
      "config.SFparams.n_3": n_3
       }
    return Grid