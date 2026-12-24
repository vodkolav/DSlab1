
import numpy as np
from Rockets.Geometry import circumference, normals, Magn, cslice, pol2cart,\
                            cart2pol, Cart2Pol, intersections, slerp, rarefactions, segments,\
                            interp, interp_parametric, bimodal_means, grain
from Rockets.Equations import EquationsManager
from Benchmarking.sensors.Harvester import Harvester

from Benchmarking.telemetry_manager import Telemetry




class Lagrangian:

    def __init__(self, func, physics, n = 1000, Delta_r = None, window_size=50, interp_method = 'manydumb'):
        """Simulate SRM burnback

        Args:
            func (def): function defining the curve. must be of form Radius = f(Theta)
            hull_radius (int, optional): _description_. Defaults to 4.
            n (int, optional): simulation points. Defaults to 1000.
            d (float, optional): step size. Defaults to None (automatic).
            window_size (int, optional): window size for intersections detection. Defaults to 50.
            interp_method (str, optional): interpolation method for filling of rearefactions. Defaults to 'manydumb'.

        Raises:
            ValueError: _description_
            ValueError: _description_
        """

        self.tele = Telemetry()
        #Settings
        if window_size < 2:
            raise ValueError('window_size must be >= 2')
        self.window_size = window_size

        hrvstrconf = {"varnames": ["self.SimStep","self.Web", "self.Time", "P_c", "Thrust"],
                      "on_size_mismatch": "error"}

        self.harvester = Harvester(None, **hrvstrconf)

        avail_methods = ['dumb', 'manydumb', 'interp', 'interp_parametric', 'slerp']
        if interp_method not in avail_methods:
            raise ValueError("method must be one of " + str(avail_methods) + " given: " + interp_method)
        self.method = interp_method

        self.Ph: Physics = physics
        self.func = func
        self.n = n
        self.Delta_r = Delta_r 
        self.Delta_x = Delta_r 
        # TODO: validations of func and casing size

        # Caching variables: only relevant to current step.


    def step0(self):
#Create Grain

        self.SimStep=-2
        self.Time = 0
        self.Web = 0
        self.I, self.R, self.T, X, Y  = grain(self.func, self.n)
        self.XY = np.stack((X,Y), axis=1)

        self.validate_grain()

        self.N = normals(self.XY)
        self.S = segments(self.XY)
        self.M = Magn(self.S)
        E = self.XY

        # no points are filtered
        F = np.zeros_like(self.I)
        # all points are born 
        self.B = np.ones_like(self.I)
        # assume that at initiation all points are active
        self.A = np.ones_like(self.I) 

        self.dump_curves(locals())

        self.SimStep=-1

        self.Delta_x = bimodal_means(self.M).min() * 2

        self.I, self.XY, self.A = self.treat_holes(self.I, self.XY)
        E = self.XY
        F = np.zeros_like(self.I)
        self.N = normals(self.XY)
        self.Delta_x = bimodal_means(self.M).max() * 2
      
        self.Delta_r = self.Delta_r if bool(self.Delta_r) else self.Delta_x * 2
        self.dump_curves(locals())


    def dump_curves(self, fnlocals):
        pass

    def dump_curves1(self, fnlocals):
        pass

    def dump_intersections(self, fnlocals):
        pass

    def dump_fillings(self, fnlocals):
        pass

    def dump_simulation(self, fnlocals):
        # harvester does not have to attach to something. It can be used like this as well.
        self.harvester.collect(fnlocals=fnlocals)


    def validate_grain(self):
        if any(self.R < 0):
            raise ValueError("Grain validation error: shape Radius cannot be negative")
        if any(self.R > self.Ph.hr):
            raise ValueError("Grain validation error: initial shape outside of the casing")


    def curve_intersections(self, XY):
        """Find intersections within sliding windows.
        For each window start, test the first ray (index i=start) against all following rays in the window.
        Return compact arrays of hits (i, j, ti, tj, Px, Py)."""


        n = XY.shape[0]


        filt = np.zeros(n).astype(bool)
        newXY = np.zeros((0,2))
        newI = np.zeros(0)

        # TODO: use numpy sliding window?
        # https://medium.com/@whyamit404/understanding-sliding-window-in-numpy-50c86cac822b

        i = 0 

        while i < n :
            j = 0 
            c0 = XY[i]            # segment origin
            v0 = self.S[i]        # segment direction

            sl = cslice(i+2, i+self.window_size, n)

            c_block = XY[sl] # segments origin
            v_block = self.S[sl] # segments direction
            # rest of the vectors in window (shifted by 2 to avoid adjacent segments)
            # Adjacent segments by definition intersect at their shared vertex, which is not a valid intersection for our purposes. 
            # By shifting by 2, we ensure that we are only checking for intersections between non-adjacent segments.

            
            ti, tj, valid = intersections(c0, v0, c_block, v_block) 
            # valid = valid & (((l < ti) & (ti  < u)) | ((l < tj ) & (tj < u)))


            # whether intersection is within bounds of segment i (belonging to XY point I)
            condi = (0 <= ti) & (ti <= 1)
            # whether intersection is within bounds of segment j
            condj = (0 <= tj) & (tj <= 1)

            pois = ~valid | (condi & condj) # points of interest

            P = c0 + np.stack((ti,ti), axis=1) * v0

            if any(condi & condj):
                j_block = np.max(np.where(condi & condj))
                j = i + 2 + j_block
                sl = cslice(i+1,j+1,n)
                filt[sl] = True

                self.dump_intersections(locals())

                newXY = np.concatenate((newXY, P[j_block:j_block+1,:]), axis=0) 
                newI = np.concatenate((newI, [j]), axis=0)
                i = j+1 # skip checking all the points between i and j
                # once the outermost caustic is found, we don't need 
                # to check all the inner ones - they are deleted in any case
            else:
                i+=1

        return filt, ((newI+1) % n).astype(int), newXY


    def interpolate(self, XY1, i, s, p, method):
        XY_new = []
        i_new = []

        # self.tele.brpt(p>10)

        if method in ('manydumb'):
            ofsts = np.linspace([0,],[1,],p+2)[1:-1]

            wat = np.dot(ofsts, s.T)

            j = cslice(i,i+1,XY1.shape[0])
            XY_new  = XY1[j,:] + wat 
            onns = np.ones(p)

            i_new = onns * (j) 


        elif method == 'interp':
            # first, calculate x values where y needs to be interpolated
            XY_new = self.interpolate(XY1, i,s,p, method = 'manydumb')
            slc = cslice(i-3,i+3, XY1.shape[0])
            try:
                XY_new = interp(XY1[slc,:], XY_new)
            except Exception as e:
                self.tele.error(e)


        elif method == 'interp_parametric':

            w=2 # half-width of the interpolation chord window 

            ofsts = np.linspace(0,1,p+2)[1:-1]

            slc = cslice(i-w,i+w+1, XY1.shape[0])

            XY_v = XY1[slc,:]
            d_v = self.M[slc]
            d_v = np.concatenate([[0], d_v[:-1]])
            t_v =  np.cumsum(d_v)

            t_new = t_v[w] + d_v[w+1] * ofsts

            onns = np.ones(p)

            ii = cslice(i,i+1,XY1.shape[0])
            i_new = onns * (ii) 

            # try:
            XY_new = interp_parametric(XY_v, t_v, t_new)
            # except Exception as e:
            #     self.tele.error(e)

            XY = np.vstack([XY_v, XY_new])
            T  = np.hstack([t_v, t_new])
            I  = np.hstack([slc, i_new])
            L  = ['v']*len(slc) + ['n']*len(i_new)
            self.dump_fillings(locals())

        elif method == 'slerp':
            # not working! 
            f,t = cslice(i-1,i+1, XY1.shape[0])
            newN = slerp(self.N[f,:], self.N[t,:], self.Delta_r)
            XY_new = self.advance(XY1[f,:], newN, self.Delta_r, True)
            onns = np.ones(XY_new.shape[0])

        else: 
            raise KeyError(f" method {method} not recognized")

        return XY_new, i_new


    def fill(self, I, XY1, divergents):


        if self.method == 'dumb':
                # simplest interpolation: just add half the segment vector to the start point of the segment
                newXY = XY1[divergents] + self.S[divergents] * 0.5
                newI = I[divergents]
        else:
            # add multiple points along the segment vector

            I_d = I[divergents] # indices of the divergent segments

            S_d = self.S[divergents,:,None] # segments direction vectors of divergents
                                            # The 'None' pre-expands S into 3rd dimension 
                                            # so that s elements play nicely with np.dot down the line

            l_d = self.M[divergents]  # lengths of those segments

            P_d = (l_d/self.Delta_x).astype(int) # number of points to add along each such segment


            newXY = np.zeros((0,2))
            newI = np.zeros(0)

            for i,s,p in zip(I_d, S_d, P_d):
                onns = np.ones(p)

                try: 
                    method = self.method
                    xy, ii = self.interpolate(XY1, i, s, p, method= method)
                except Exception as e:
                    self.tele.warning(e)
                    method="manydumb"
                    xy, ii = self.interpolate(XY1, i, s, p, method = method) # fallback


                

                newXY = np.concatenate((newXY, xy), axis=0)

                newI = np.concatenate((newI, ii), axis=0)

            newI = newI.astype(int)+1
            # newI, newXY

        return newI, newXY


    def active(self, XY):
        # Note: this assumes the center of hull is at (0,0)
        # otherwise it will give incorrect result
        self.R, self.T = Cart2Pol(XY)
        A = self.R < self.Ph.hr  # [self.A]

        # move inactive points precisely to casing
        # NOTE: "precisely" interferes with detecting active points.
        # "shadow" active points are produced because "self.R < self.Ph.hr" occasionally
        # returns false positives due to precision loss in cart<>pol conversions.
        # Here "+ self.Delta_r * 0.0001" is a temp workaround that moves them
        # a tiny bit outside the casing, preventing false positives. 
        # TODO: implement pointwise update/insert on A, just like F, B, ...

        self.R[~A] = self.Ph.hr + self.Delta_r * 0.0001
        X,Y = pol2cart(self.R, self.T)
        XY = np.stack((X,Y), axis=1) 
        return A, XY


    def advance(self, O, N, d, A):
        dd = np.ones([2,1]) * d
        E =  O + (dd * A).T * N
        return E


    def treat_holes(self, I1, XY1):
# I2  
# detect rarefactions
        divergents = rarefactions(self.M, self.Delta_x)

# birth new points for filling the rarefactions
        iI, iXY =  self.fill(I1, XY1, divergents )

        XY2 = np.insert(XY1, iI, iXY, axis=0)
        I2 = np.arange(XY2.shape[0])


        iB = np.ones_like(iI)*2 # brr=2; born from rarefactions has value 2 in B

        self.B = np.insert(self.B, iI, iB, axis=0)

# detect points that reached casing, mark them as inactive and make them flush with the casing
        A2, XY2 = self.active(XY2)

        self.S = segments(XY2)
        self.M = Magn(self.S)


        return I2, XY2, A2


    def step(self, I, XY, A):
# I
# Advance all points in their Normal direction
        self.N = normals(XY)

        E = self.advance(XY, self.N, self.Delta_r, A)
        if not (XY.shape[0]  == self.N.shape[0] == I.shape[0]):
            raise ValueError('All inputs must have same length')

# detect caustics
        self.S = segments(E)

        F, iI, iXY  = self.curve_intersections(E) # *(1+s*0.1)
        # F (filter) is True where the points should be filtered out / dropped
        # maybe make it Keep instead? 

        self.dump_curves(locals())

        # from this point on the old I, XY, A are obsolete
        # e.g all is prev step

# I1

# keep filter and "Born" label consistent with XY by inserting zeros 
# (e.g do not filter) where new points are born
        iF = np.zeros_like(iI).astype(bool)
        F1 = np.insert(F, iI, iF, axis=0)

        # B is for Born (isNew renamed to B)
        B = np.zeros_like(I)
        iB = np.ones_like(iI) # bis=1 ; born from intersections has value B=1
        B = np.insert(B, iI, iB, axis=0)

# Insert new points where caustic intersects itself 
        XY1 = np.insert(E, iI, iXY, axis=0)

# Filter caustics points
        if F1.size != 0: #TODO should check if filt has any True instead
            XY1 = XY1[~F1]
            self.B = B[~F1]

        I1 = np.arange(XY1.shape[0])

        self.S = segments(XY1)
        self.M = Magn(self.S)

        I2, XY2, A2 = self.treat_holes(I1, XY1)

# calculate active perimeter and the physics. 
        Perimeter = np.sum(self.M*A2)


        inpt = {r"J_{s}": Perimeter, r"Delta_{r}": self.Delta_r}

        Thrust, Delta_t, P_c = self.Ph.calculate(inpt)

        self.Web+=self.Delta_r
        self.Time+=Delta_t

        npoints = A2.sum() # active points
        tpoints = len(self.I) # total points
        #TODO: think about dropping inactive points for effeciency. 
        # but careful, we need some of them for derivatives
        self.tele.ping("step:", self.SimStep, 
                       " | points(active,total): (", npoints, tpoints, 
                       ") | perimeter:", Perimeter)

        self.dump_simulation(locals())

        return I2, XY2, A2


    def step_summary(self, mode = "data"):
        if mode == "index":
            return self.SimStep
        else:
            return self.HSsim.last_step()


    def case_summary(self):
        return self.harvester.results()


    def run(self, steps = 1, *args, **kwargs):
        """runs the simulation

        Args:
            steps (int, optional): max simulation steps. Defaults to 1.

        Returns:
            dict: dictionary of results data
        """

        self.step0()

        self.tele.print('Simulation step size(d):', self.Delta_r)
        self.tele.print('Simulation Steps:', steps)
        self.tele.print('Curve points (n):', self.n)

        self.Web = 0
        self.Time = 0

        for self.SimStep in range(steps+1):

            res = self.step(self.I, self.XY, self.A )

            self.I, self.XY, self.A = res

            if sum(self.I.shape) >  self.n * 20 :
                self.tele.error("too many points, stopping simulation")
                break

            if sum(self.A) == 0:
                self.tele.print("everything's burnt")
                break

        if self.SimStep == steps:
            self.tele.warning(f"Max steps ({steps}) reached. The simulation might be incomplete!")

        #TODO return the performance curve. think more on representation
        return self.case_summary()


class Physics(EquationsManager):

    def __init__(self, canvas, overrides: dict = {}):
        super().__init__(canvas)
        self.inputs = [r"J_{s}", r"Delta_{r}"]
        self.outputs = [r"F", r"Delta_{t}", r'P_c']

        self.overrides(overrides)

        self.make_replacements()

        self.expressions = {E: self.substitute(self.expression(E)) for E in self.outputs}

        self.lambdas = {name: self.lambdify(expr) for name, expr in self.expressions.items()}


    def calculate(self, input: dict):

        results = {}

        for Outpt, (Lambda,Vars) in self.lambdas.items():
            Inpts = [input[v.name] for v in Vars]
            results[Outpt] = Lambda(*Inpts)

        return results.values()


    @property
    def hr(self):
        # hull radius
        return self.expression("R")