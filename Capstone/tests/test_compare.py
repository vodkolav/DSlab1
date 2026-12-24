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


dataroot = "/home/michael/Studies/DSlab/Capstone/data/"

dest = dataroot + "data/Generated-dbg/"



# files = SFparams.from_screenshots(dataroot + "SFs")
# dicts = SFparams.from_consts()
# chosengrid = {
#       "config.SFparams": dicts,
#        }   
#case_template = simppl.case_template()
#case_template["tracks"].pop('profile')
# bench.set_cases(cases) # res) 


bench = Bench(benchmarks_root=dataroot + "benchmarks",
              output_root= dataroot + "output",
            #    folder="20261110/1737",
            #  onerror = "skip" ) 
            onerror = "fail" ) 

bench.np_orient = "horz"


bench.configure(CompareSimsPipeline)


template = Templatase.Template("Lagrangian")

LagrGrid = SFparams.grid_from_ranges()

bench.unfurl_grid(template, LagrGrid)

# bench.unfurl_grid(Templatase.get("FemSim"), FEMGrid)

bench.run_experiments()

Experiment_Log = bench.TrackWithID('log')
    
logdf, log_cmap = preproc_log_data(Experiment_Log)


before = logdf.shape
logdf = logdf.drop_duplicates('time', keep = 'last')
if logdf.shape != before:
    bench.TELE.warning("Experiment Log has duplicate records", "shape before:", before, "shape after:", logdf.shape)


L = Log(logdf, log_cmap, hover_data = ['message','traceback'],  render_mode = 'SVG')

save_fig(L, save_path = bench.output_folder +  "/Log.html")