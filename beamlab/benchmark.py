"""Generate a reproducible mesh-convergence CSV for a uniformly loaded beam."""
import argparse
import csv
from dataclasses import replace
from .solver import Beam, solve

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',default='convergence.csv');args=p.parse_args()
    b=Beam(support='simply-supported',point=0,uniform=1000)
    with open(args.output,'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['elements','max_sampled_error_m','relative_error','force_residual_N','moment_residual_Nm'])
        for n in (1,2,4,8,16,32,64):
            s=solve(replace(b,elements=n));w.writerow([n,s['max_error'],s['relative_error'],s['force_residual'],s['moment_residual']])
            print(f"{n:3} elements: {s['max_error']*1000:.8f} mm error")

if __name__=='__main__': main()
