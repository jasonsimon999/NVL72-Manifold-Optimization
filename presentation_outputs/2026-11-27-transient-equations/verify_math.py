import numpy as np
from nvl72.dynamic.settings import settings
from nvl72.dynamic.control import actuate
from nvl72.dynamic.thermal import advance
from nvl72.orifices import coefficient,bore_from_coefficient
from nvl72.components import friction_factor
from nvl72.dynamic.simulation import objective_score
s=settings();rng=np.random.default_rng(72)
u=rng.random(100);cmd=rng.random(100);dt=2
err=cmd-u;delta=np.where(abs(err)>.005,err*(1-np.exp(-dt/15)),0)
np.testing.assert_allclose(actuate(u,cmd,s,dt),np.clip(u+np.clip(delta,-dt/90,dt/90),0,1))
for d,D,rho in zip(rng.uniform(.001,.005,100),np.full(100,.008),rng.uniform(990,1050,100)):
 a=np.pi*d*d/4;b=d/D;cd=.62
 k=(np.sqrt(1-b**4*(1-cd**2))-cd*b*b)**2/(2*rho*cd*cd*a*a)
 np.testing.assert_allclose(k,coefficient(d,D,rho,cd),rtol=1e-12)
 z=np.pi*D*D/4*np.sqrt(2*rho*k);inv=D/(1+cd*cd*(2*z+z*z))**.25
 np.testing.assert_allclose(inv,bore_from_coefficient(k,D,rho,cd),rtol=1e-12)
Re=np.geomspace(1e-3,1e7,100);eps=.001;lam=np.clip((Re-2300)/1700,0,1)
f=(1-lam)*64/Re+lam*(-1.8*np.log10((eps/3.7)**1.11+6.9/np.maximum(Re,2300)))**-2
np.testing.assert_allclose(f,friction_factor(Re,eps))
Ts=rng.uniform(40,80,100);Tf=rng.uniform(40,65,100);Q=rng.uniform(0,5800,100);m=rng.uniform(.01,.2,100);R=np.full(100,.004);Cs=np.full(100,12000.)
newS,newF,removed,res=advance(Ts,Tf,Q,m,40,R,Cs,1200,4120,dt)
np.testing.assert_allclose(Cs*(newS-Ts)/dt,Q-(newS-newF)/R,atol=1e-7)
np.testing.assert_allclose(1200*(newF-Tf)/dt,(newS-newF)/R-m*4120*(newF-40),atol=1e-7)
a={'peak_chip_C':81.,'rms_flow_error':.2,'max_abs_flow_error':.4,'average_aux_W':200.,'peak_head_kPa':100.,'valve_full_cycles':5.}
b={'average_pump_W':300.,'peak_head_kPa':120.}
j=1/80+.5*.2+.25*.4+.5*200/300+.25*100/120+.1*5/27
np.testing.assert_allclose(j,objective_score(a,s,b))
print('PASS: actuator, pressure-loss/inverse, friction, discrete thermal balances and score independently match code.')
