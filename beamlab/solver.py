"""Linear-elastic, constant-section Euler–Bernoulli beam, SI units.

Positive displacement and applied forces point down. Positive bending moment
is sagging; support reaction forces are reported positive upwards.
"""
from dataclasses import dataclass
from math import isfinite, sqrt


@dataclass(frozen=True)
class Beam:
    length: float = 3.0
    young: float = 200e9
    width: float = 0.06
    depth: float = 0.12
    support: str = 'cantilever'
    point: float = 1000.0
    position: float = 1.0  # fraction of length
    uniform: float = 0.0
    elements: int = 16

    def validate(self):
        limits = {'length': (0.1, 100), 'young': (1e6, 1e13),
                  'width': (0.001, 10), 'depth': (0.001, 10),
                  'point': (-1e9, 1e9), 'uniform': (-1e9, 1e9),
                  'position': (0, 1)}
        for name, (lo, hi) in limits.items():
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) or not lo <= v <= hi:
                raise ValueError(f'{name} must be a finite number between {lo:g} and {hi:g}')
        if self.support not in ('cantilever', 'simply-supported'):
            raise ValueError('Unknown support type')
        if type(self.elements) is not int or not 1 <= self.elements <= 128:
            raise ValueError('elements must be an integer from 1 to 128')

    @property
    def inertia(self):
        return self.width * self.depth**3 / 12


def hermite(t, h):
    """Cubic shape functions for [v1, theta1, v2, theta2]."""
    return (1-3*t*t+2*t**3, h*(t-2*t*t+t**3), 3*t*t-2*t**3, h*(-t*t+t**3))


def stiffness(ei, h):
    scale = ei / h**3
    a = ((12, 6*h, -12, 6*h), (6*h, 4*h*h, -6*h, 2*h*h),
         (-12, -6*h, 12, -6*h), (6*h, 2*h*h, -6*h, 4*h*h))
    return [[scale*x for x in row] for row in a]


class BandMatrix:
    """Symmetric matrix storing the lower band only: O(n*b) storage."""
    def __init__(self, n, bandwidth=3):
        self.n, self.b = n, bandwidth
        self.rows = [[0.0]*(bandwidth+1) for _ in range(n)]

    def get(self, i, j):
        if i < j: i, j = j, i
        return self.rows[i][i-j] if i-j <= self.b else 0.0

    def add(self, i, j, value):
        if i < j: i, j = j, i
        if i-j > self.b: raise ValueError('Entry outside band')
        self.rows[i][i-j] += value

    def multiply(self, x):
        return [sum(self.get(i,j)*x[j] for j in range(max(0,i-self.b),min(self.n,i+self.b+1))) for i in range(self.n)]

    def solve(self, rhs):
        """Banded Cholesky (SPD), O(n*b²) time. No external solver."""
        n,b = self.n,self.b
        l = BandMatrix(n,b)
        for i in range(n):
            for j in range(max(0,i-b),i+1):
                v = self.get(i,j)-sum(l.get(i,k)*l.get(j,k) for k in range(max(0,i-b,j-b),j))
                if i == j:
                    if v <= 0 or not isfinite(v): raise ArithmeticError('Stiffness matrix is not positive definite')
                    l.add(i,j,sqrt(v))
                else: l.add(i,j,v/l.get(j,j))
        y = [0.0]*n
        for i in range(n):
            y[i]=(rhs[i]-sum(l.get(i,j)*y[j] for j in range(max(0,i-b),i)))/l.get(i,i)
        x=[0.0]*n
        for i in range(n-1,-1,-1):
            x[i]=(y[i]-sum(l.get(j,i)*x[j] for j in range(i+1,min(n,i+b+1))))/l.get(i,i)
        return x


def exact_displacement(b, x):
    """Closed-form superposition, independent of FE assembly; metres."""
    L,a,P,q,ei=b.length,b.length*b.position,b.point,b.uniform,b.young*b.inertia
    if b.support=='cantilever':
        p=P*x*x*(3*a-x)/(6*ei) if x<=a else P*a*a*(3*x-a)/(6*ei)
        u=q*x*x*(6*L*L-4*L*x+x*x)/(24*ei)
    else:
        c=L-a
        p=P*c*x*(L*L-c*c-x*x)/(6*L*ei) if x<=a else P*a*(L-x)*(L*L-a*a-(L-x)**2)/(6*L*ei)
        u=q*x*(L**3-2*L*x*x+x**3)/(24*ei)
    return p+u


def solve(b):
    b.validate()
    n,L,ei=b.elements,b.length,b.young*b.inertia
    h=L/n; dof=2*(n+1); K=BandMatrix(dof); F=[0.0]*dof
    ke=stiffness(ei,h)
    q=b.uniform; fe=(q*h/2,q*h*h/12,q*h/2,-q*h*h/12)
    for e in range(n):
        ids=range(2*e,2*e+4)
        for i,gi in enumerate(ids):
            F[gi]+=fe[i]
            for j in range(i+1): K.add(gi,2*e+j,ke[i][j])
    a=b.position*L; e=min(n-1,int(a/h)); t=min(1.0,max(0.0,(a-e*h)/h))
    for j,shape in enumerate(hermite(t,h)): F[2*e+j]+=b.point*shape
    fixed={0,1} if b.support=='cantilever' else {0,2*n}
    free=[i for i in range(dof) if i not in fixed]
    reduced=BandMatrix(len(free))
    for i,gi in enumerate(free):
        for j in range(max(0,i-3),i+1): reduced.add(i,j,K.get(gi,free[j]))
    u=[0.0]*dof
    for i,v in zip(free,reduced.solve([F[i] for i in free])): u[i]=v
    residual=[v-f for v,f in zip(K.multiply(u),F)]
    ra=-residual[0]; rb=-residual[2*n] if b.support=='simply-supported' else 0.0
    m0=residual[1] if b.support=='cantilever' else 0.0
    # Reactions from FE residual; internal actions from section equilibrium.
    xs=sorted(set([L*i/(n*16) for i in range(n*16+1)]+[a]))
    samples=[]
    for x in xs:
        e=min(n-1,int(x/h)); t=min(1.0,max(0.0,(x-e*h)/h))
        v=sum(u[2*e+j]*shape for j,shape in enumerate(hermite(t,h)))
        m=m0+ra*x-q*x*x/2-b.point*max(0,x-a)
        samples.append({'x':x,'deflection':v,'exact':exact_displacement(b,x),'moment':m,'stress':m*b.depth/(2*b.inertia)})
    # Include both sides of point load for a true vertical shear jump.
    shear=[]
    for x in xs:
        if x==a:
            if x>0: shear.append({'x':x,'value':ra-q*x})
            if x<L: shear.append({'x':x,'value':ra-q*x-b.point})
        else: shear.append({'x':x,'value':ra-q*x-(b.point if x>a else 0)})
    peak=max(samples,key=lambda p:abs(p['deflection']))
    exact_peak=max(abs(s['exact']) for s in samples)
    error=max(abs(s['deflection']-s['exact']) for s in samples)
    force_error=ra+rb-b.point-q*L
    moment_error=rb*L-m0-b.point*a-q*L*L/2
    return {'inertia':b.inertia,'ei':ei,'dof':dof,'free_dof':len(free),'reactions':{'left':ra,'right':rb,'left_moment':m0},
            'peak_deflection':peak['deflection'],'peak_x':peak['x'],'peak_stress':max(abs(s['stress']) for s in samples),
            'max_error':error,'relative_error':error/exact_peak if exact_peak>1e-20 else 0.0,
            'force_residual':force_error,'moment_residual':moment_error,'samples':samples,'shear':shear,
            'warnings':(["Beam is not slender (L/depth < 10); shear deformation may be significant."] if L/b.depth<10 else [])+
            (["Deflection exceeds 2% of span; small-deflection theory may be inaccurate."] if abs(peak['deflection'])/L>0.02 else [])}
