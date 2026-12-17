import warnings

# Ignore all FutureWarnings globally
warnings.filterwarnings("ignore", category=FutureWarning)

import os
from copy import deepcopy
import numpy as np

from Rockets.Pipelines.CompareSims import CompareSimsPipeline
from Rockets.Pipelines.SimPipeline import SimPipeline

from Rockets.Simulation.Plots import preproc_log_data, Log, save_fig
import SFparams 
from Benchmarking.Benchmarking import Bench
from Benchmarking.utils import JQ, describe
from Rockets import Templatase

print(os.getcwd())

Scale = 0.05

simParams = {"Lagrangian": 
                {
                "Class": "Lagrangian",
                "steps": 500,
                "Delta_r": 0.001,
                "n": 800,
                "window_size": 100, 
                "interp":  "interp_parametric" #'manydumb'
                },
             "FemSim": dict(
                Class="FemSim",
                nm_o=500, 
                nm_i=100, 
                C_pf=1e8, 
                Ro=1.0 * Scale, 
                Ri=0.1 * Scale,
                Delta_r = 0.01 * Scale)
            }


PhysicsParams = {"Lagrangian": {
                    'L': 1,
                    'R': 0.1,
                    'd_t': 0.05,
                    'd_e': 0.1505,
                    'a': 1.24e-5,
                    'n': 0.4,
                    'rho_p': 1600,
                    'C_star': 1500,
                    'C_{FO}': 1.6,
                    'gamma': 1.2,
                    'P_a': 101325.0,
                    'R_{P}': 1/70,
                },
                "FemSim": dict(
                    d_t = 0.05,
                    a = 1.24e-5,
                    n = 0.4,
                    rho_p = 1600.0,
                    C_star = 1500.0,
                    P_a = 101325.0)
        }

# TODO: maybe better to establish some kind of reference here
AuxParams = {
    "steps": 100,
    "R": Scale
}

tracks = {
    "Lagrangian": {
        "curves": {
            "sensor": "harvest",
            "func_name": "dump_curves", 
            "varnames": ["self.I", "self.XY", "self.A", "self.B", "F",
                         "self.SimStep", "self.N", "E", "self.Delta_r"],
            "on_size_mismatch": "error"},
        "simulation": {
            "sensor": "harvest",
            "func_name": "dump_simulation", 
            "varnames": ["self.SimStep","self.Web", "self.Time",
                        "Perimeter", "npoints", "tpoints", "Thrust", "P_c"],
            "on_size_mismatch": "error"},

        "Pipeline": {
            "sensor": "timer",
            "func_name": ["init_physics", "init_sim", "run_case", "post_case"], 
            "Class": "CompareSimsPipeline",
            "precision": "s"}
        },

    "FemSim": {
        "curves": {
            "sensor": "harvest",
            "Class": "FemSim",
            "func_name": "dump_curves", 
            "varnames": ["I", "X", "Y", "SimStep", "lvl", "patch", "npoints"],
            "on_size_mismatch": "error"},
        "mesh": {
            "sensor": "harvest",
            "Class": "FemSim",
            "func_name": "dump_mesh", 
            "varnames": ["mesh_ref.x", "mesh_ref.y", "triangles", "S_ref"],
            "on_size_mismatch": "warn",
            "break_2d_vectors": False},
        "simulation": {
            "sensor": "harvest",
            "Class": "FemSim",
            "func_name": "dump_simulation", 
            "varnames": ["SimStep", "Web", "Time", 
                         "Perimeter", "npoints", "tpoints", "Thrust", "P_c"],
            "on_size_mismatch": "error"},
        "Pipeline": {
            "sensor": "timer",
            "Class": "CompareSimsPipeline",
            "func_name": ["init_physics", "init_sim", "run_case", "post_case"], 
            "precision": "s"
            }
        }
    }

dataroot = "/home/michael/Studies/DSlab/Capstone/data/"

dest = dataroot + "data/Generated-dbg/"


def signature(sf: dict, sim:dict):

    fields = ["Class"]
    a = [f"{k}={v}" for k,v in sim.items() if k in fields]
    b = [f"{k}={v}" for k,v in sf.items()]

    b.extend(a)

    # a.extend([f"{k}={v}" for k,v in sim.items()])
    return " ".join(b)


SFpDefault = {'m': 6,
 'a': 0.5,
 'b': 0.5,
 'n_1':0.4 ,
 'n_2': 1,
 'n_3': 1,
 's' : Scale # 0.01
 }

# files = SFparams.from_screenshots(dataroot + "SFs")
# dicts = SFparams.from_consts()
# chosengrid = {
#       "config.SFparams": dicts,
#        }   

def get(s):
    template = {
          "config":{
              "SFparams": SFpDefault,
              "simulation": simParams[s],
              "Physics": PhysicsParams[s],
              "Aux": AuxParams},
          "ID":{},
          "summary":{},
            #   "file": p["file"],
            #   "case_signature": signature(p["SFparams"], simParams[s])},
          "tracks": tracks[s]
          }
    return deepcopy(template)



n_1 = np.round(np.arange(-2.59,2.99, .845),2)
n_2 = np.round(np.arange(-2.59,2.99, .845),2)
n_3 = np.round(np.arange(-2.59,2.99, .802),2)

LagrGrid = {
       "config.simulation.Class": ["Lagrangian"],
      # "config.SFparams.n_1": n_1,
        "config.SFparams.n_2": n_2,
    #  "config.SFparams.n_3": n_3
       }   

FEMGrid = {
       "config.simulation.Class": ["FemSim"],
     #  "config.SFparams.n_1": n_1,
       "config.SFparams.n_2": n_2[-2:],
    #  "config.SFparams.n_3": n_3
       }   

bench = Bench(benchmarks_root=dataroot + "benchmarks",
              output_root= dataroot + "output",
            #    folder="20261110/1737",
              onerror = "fail")

bench.np_orient = "horz"


#case_template = simppl.case_template()
#case_template["tracks"].pop('profile')

bench.configure(CompareSimsPipeline)


# bench.set_cases(cases) # res) 
# bench.unfurl_grid(Templatase.get("Lagrangian"), LagrGrid)

bench.unfurl_grid(get("FemSim"), FEMGrid)



bench.run_experiments()

Experiment_Log = bench.TrackWithID('log')
    
logdf, log_cmap = preproc_log_data(Experiment_Log)


before = logdf.shape
logdf = logdf.drop_duplicates('time', keep = 'last')
if logdf.shape != before:
    bench.TELE.warning("Experiment Log has duplicate records", "shape before:", before, "shape after:", logdf.shape)


L = Log(logdf, log_cmap, hover_data = ['message','traceback'],  render_mode = 'SVG')

save_fig(L, save_path = bench.output_folder +  "/Log.html")