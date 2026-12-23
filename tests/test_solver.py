import unittest
from dataclasses import replace
from beamlab.solver import Beam, BandMatrix, exact_displacement, hermite, solve, stiffness

class TestSolver(unittest.TestCase):
    def check_equilibrium(self,r):
        self.assertAlmostEqual(r['force_residual'],0,places=4)
        self.assertAlmostEqual(r['moment_residual'],0,places=4)
    def test_band_cholesky(self):
        a=BandMatrix(3,1)
        for i in range(3): a.add(i,i,2)
        a.add(1,0,-1);a.add(2,1,-1)
        for x,y in zip(a.solve([1,0,1]),[1,1,1]):self.assertAlmostEqual(x,y)
    def test_element_symmetry(self):
        k=stiffness(2,3)
        self.assertEqual(k,[list(x) for x in zip(*k)])
        for row in k:self.assertAlmostEqual(row[0]+row[2],0)
    def test_shape_functions(self):
        self.assertEqual(hermite(0,2),(1,0,0,0));self.assertEqual(hermite(1,2),(0,0,1,0))
    def test_cantilever_tip(self):
        b=Beam(elements=4);r=solve(b);self.assertAlmostEqual(r['peak_deflection'],b.point*b.length**3/(3*b.young*b.inertia),places=10)
        self.assertAlmostEqual(r['reactions']['left_moment'],-b.point*b.length,places=6);self.check_equilibrium(r)
    def test_cantilever_uniform(self):
        b=Beam(point=0,uniform=1500,elements=4);r=solve(b);self.assertAlmostEqual(r['peak_deflection'],b.uniform*b.length**4/(8*b.young*b.inertia),places=10);self.check_equilibrium(r)
    def test_simply_supported_center(self):
        b=Beam(support='simply-supported',position=.5,elements=4);r=solve(b);self.assertAlmostEqual(r['peak_deflection'],b.point*b.length**3/(48*b.young*b.inertia),places=10);self.assertAlmostEqual(r['reactions']['left'],b.point/2,places=6);self.check_equilibrium(r)
    def test_simply_supported_uniform(self):
        b=Beam(support='simply-supported',point=0,uniform=1000,elements=4);r=solve(b);self.assertAlmostEqual(r['peak_deflection'],5*b.uniform*b.length**4/(384*b.young*b.inertia),places=10);self.check_equilibrium(r)
    def test_off_node_load(self):
        b=Beam(support='simply-supported',position=.37,elements=12,uniform=250);r=solve(b);self.check_equilibrium(r);self.assertLess(r['relative_error'],0.001)
        self.assertAlmostEqual(r['reactions']['left'],b.point*(1-b.position)+b.uniform*b.length/2,places=5)
    def test_convergence(self):
        b=Beam(support='simply-supported',point=0,uniform=1000,elements=2);a=solve(b)['max_error'];c=solve(replace(b,elements=4))['max_error'];self.assertAlmostEqual(a/c,16,places=5)
    def test_zero_load(self):
        r=solve(Beam(point=0,uniform=0));self.assertEqual(r['peak_deflection'],0);self.assertEqual(r['relative_error'],0)
    def test_negative_load(self):
        r=solve(Beam(point=-1000));self.assertLess(r['peak_deflection'],0);self.check_equilibrium(r)
    def test_endpoint_load(self):
        r=solve(Beam(support='simply-supported',position=0));self.assertAlmostEqual(r['peak_deflection'],0);self.check_equilibrium(r)
    def test_invalid(self):
        for b in [Beam(length=0),Beam(elements=0),Beam(elements=2.5),Beam(young=float('nan')),Beam(support='unknown'),Beam(position=1.1)]:
            with self.assertRaises(ValueError):solve(b)
    def test_stress(self):
        b=Beam(elements=4);r=solve(b);self.assertAlmostEqual(r['peak_stress'],b.point*b.length*b.depth/(2*b.inertia),places=3)

if __name__=='__main__': unittest.main()
