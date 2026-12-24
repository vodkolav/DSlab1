# helper for generation of case templates

from copy import deepcopy


Core = 0.4
Scale = 0.05

simParams = {"Lagrangian": 
                {
                "Class": "Lagrangian",
                # "steps": 500,
                "Delta_r": 0.001,
                "n": 800,
                "window_size": 70, 
                "interp_method":  "interp_parametric" #'manydumb'
                },
             "FemSim": dict(
                Class="FemSim",
                nm_o=1000, 
                nm_i=100, 
                C_pf=1e8, 
                Ro=Scale * 1.0, 
                Ri=Core * 0.5 * Scale,
                Delta_r = 0.005 * Scale)
            }


PhysicsParams = {"Lagrangian": {
                    'L': 1,
                    'R': Scale,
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
    "steps": 500,
    "R": Scale
}

tracks = {
    "Lagrangian": {
        "curves": {
            "sensor": "harvest",
            "func_name": "dump_curves", 
            "varnames": ["self.I", "self.XY", "self.A", "self.B", "F",
                         "self.SimStep", "self.N", "E", "self.Delta_r", "self.Delta_x"],
            "on_size_mismatch": "error"},

        "intersections": {
            "sensor": "harvest",
            "func_name": "dump_intersections", 
            "varnames": ["self.SimStep", 
                         "i", "j", "ti", "tj", "P", 
                         "valid", "condi", "condj"],
            "elems": 'pois'},

        "fillings": {
            "sensor": "harvest",
            "func_name": "dump_fillings", 
            "varnames": [ "self.SimStep", "method", "XY", "T", "I", "L", "i", "p", "w"],
            "on_size_mismatch": "warn",
            },

        "simulation": {
            "sensor": "harvest",
            "func_name": "dump_simulation", 
            "varnames": ["self.SimStep","self.Web", "self.Time",
                        "Perimeter", "npoints", "tpoints", "Thrust", "P_c"],
            "on_size_mismatch": "error"},

        "runtime": {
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
        "runtime": {
            "sensor": "timer",
            "Class": "CompareSimsPipeline",
            "func_name": ["init_physics", "init_sim", "run_case", "post_case"], 
            "precision": "s"
            }
        }
    }


def signature(sf: dict, sim:dict):

    fields = ["Class"]
    a = [f"{k}={v}" for k,v in sim.items() if k in fields]
    b = [f"{k}={v}" for k,v in sf.items()]

    b.extend(a)

    # a.extend([f"{k}={v}" for k,v in sim.items()])
    return " ".join(b)


SFpDefault = {'m': 6,
 'a': 1,
 'b': 1,
 'n_1':0.4 ,
 'n_2': 1,
 'n_3': 1,
 's' : Core*Scale # 0.01
 }


def Template(s):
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

