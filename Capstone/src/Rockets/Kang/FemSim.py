from pyfreefem import FreeFemRunner
from Rockets.Kang.saburnbackfinal import extract_contour_P1
import numpy as np
from Benchmarking.telemetry_manager import DummyTelemetryManager
from Benchmarking.sensors.Harvester import Harvester

class FemSim:

    edpscript = "Capstone/src/Rockets/Kang/burnbackpftemplate.edp"


    def __init__(self, SFparams, physics, simParams: dict, **kwargs ):

        simParams["nm_o"] = simParams.get("nm_o", self.calc_nm_o(**simParams))

        """Simulate SRM burnback with finite elements method """
        self.runner: FreeFemRunner = FreeFemRunner(self.edpscript)
        self.SFparams: dict = SFparams
        self.simParams: dict = simParams
        self.physicsParams: dict = physics
        self.tele = DummyTelemetryManager()

        hrvstrconf = {"varnames": ["SimStep", "Web", "Time", "Thrust", "P_c"],
                      "on_size_mismatch": "error"}
        self.harvester = Harvester(None, **hrvstrconf)


    def calc_nm_o(self, nm_i, Ro, Ri, **kwargs ):
            nm_o = nm_i * Ro / Ri
            return nm_o


    def dump_simulation(self, fnlocals):
        self.harvester.collect(fnlocals=fnlocals)


    def dump_curves(self, fnlocals):
        pass

    def dump_mesh(self, fnlocals):
        pass

    def run(self, *args, **kwargs):
        """runs the simulation

        Args:
            steps (int, optional): max simulation steps. Defaults to 1.

        Returns:
            dict: dictionary of results data
        """

        params = self.SFparams.copy()
        params.update(self.simParams)
        # params = self.rename_sf_params(params)
        self.tele.print("Begin FEM burnback simulation")
        mesh, S, web_vals = self.solve_burnback(**params)


        self.feed_curves(mesh, S) #TODO: make it optional
        Web, P_c, Time, Perimeter, npoints = self.pressure_profile(mesh, S, web_vals, **(self.physicsParams))
        tpoints = npoints
        Thrust = 0 # Kang does not calculate it. I might later...
        SimStep = np.arange(len(Web))

        self.dump_simulation(locals())
        self.tele.print("Complete FEM burnback simulation")
        return self.case_summary()


    def case_summary(self):
        return self.harvester.results()


    def solve_burnback(self,
        a, b, m, n_1, n_2, n_3, s,
        nm_o=100, nm_i=100, C_pf=1e8, 
        Ro=1.0, Ri=0.1, Delta_r=0.01):

        params = {
            'M': m,
            'A': a,
            'B': b,
            'N1': n_1,
            'N2': n_2,
            'N3': n_3,
            'Sc': s,
            'NMO': nm_o,
            'NMI': nm_i,
            'CPF': C_pf,
            'RO': Ro,
            'RI': Ri
        }

        exports = self.runner.execute(params)

        mesh = exports['Th']
        S = exports['S[]'] # this S is unrelated to s in func arguments. TODO: rename

        sz = np.max(S) - np.min(S)
        n_levels = int(sz/Delta_r) + 1
        web_vals = np.linspace(np.min(S), np.max(S), n_levels)

        return mesh, S, web_vals


    def pressure_profile(self, mesh, S, web_vals, 
                            rho_p = 1700.0,
                            C_star = 1400.0,
                            a = 2e-4,
                            n = 0.3,
                            d_t = 5e-2,
                            P_a = 101325.0
                            ):
        self.tele.print("Calculating pressure profile")

        # Pc_curve = np.zeros_like(web_vals)
        # Pc_curve[0] = P_a

        perimeters, npoints = extract_contour_P1(
            web_vals, 
            mesh.vertices[:,:2].T,
            mesh.triangles[:,:3].T - 1,
            S
        )

        At = np.pi * (d_t**2) / 4

        Pc_curve = np.power(
            (rho_p * perimeters * a * C_star / At),
            (1/(1 - n))
        )

        # Pc_curve = np.array(Pc_curve)
        # Pc_curve = np.maximum(Pc_curve, P_a)
        # Pc_curve[-1] = PC0
        # Pc_MPA = np.array(Pc_curve)/MPA

        # time_vals = [0]

        d_r =  np.diff(web_vals, prepend=web_vals[0])

        d_t = d_r / (a*Pc_curve**n)

        time_vals = np.cumsum(d_t)

        # for i in range(len(web_vals)-1):
        #     t_new = 0.5*((1/(a*Pc_curve[i  ]**n))+
        #                 (1/(a*Pc_curve[i+1]**n)))*(web_vals[i+1]-web_vals[i]) + time_vals[i]
        #     time_vals.append(t_new)

        return web_vals, Pc_curve, time_vals, perimeters, npoints


    def emit(self, From, web_vals):
        for S,lvl in enumerate(web_vals): 
            for j,p in enumerate(From.allsegs[S]):
                p = np.vstack([p,[np.nan, np.nan]])
                idx = np.arange(p.shape[0])
                idx = idx.max() - idx
                yield {"I": idx, "X": p[:,0], "Y": p[:,1], 
                    "SimStep": S, "lvl":lvl ,"patch": j , 
                    "npoints": p.shape[0]}


    def feed_curves(self, mesh_ref, S_ref):
        self.tele.print("Extracting curves from mesh")
        import matplotlib.tri    as mtri
        import matplotlib.pyplot as plt
        plt.ioff()
        triangles = mesh_ref.triangles[:, :3] - 1  # convert to zero-based indices
        tri = mtri.Triangulation(mesh_ref.x, mesh_ref.y, triangles=triangles)

        self.dump_mesh(locals())

        #TODO: parametrize this too
        Delta_r = self.simParams["Delta_r"]
        sz = np.max(S_ref) - np.min(S_ref)
        n_levels = int(sz/Delta_r) + 1
        web_vals = np.linspace(np.min(S_ref), np.max(S_ref), n_levels)
        
        contours = plt.tricontour(tri, S_ref, levels=web_vals,)

        for data in self.emit(contours, web_vals):
            # I, X, Y, SimStep, lvl, patch, npoints = data.values()
            self.dump_curves(data) 
