import argparse, json, time
from .io import load_instance
from .adp import solve_adp
from .models import ADPConfig
from .reporting import schedule_timeline

def main():
    p=argparse.ArgumentParser(description="Compare LP and network-flow upper-bound models for wafer-lot scheduling")
    p.add_argument("--instance",default="data/sample_instance.json")
    p.add_argument("--method",choices=["lp","nf","both"],default="both",help="run LP, network-flow, or both (default)")
    p.add_argument("--kappa",type=int,default=50); p.add_argument("--eta",type=float,default=.2)
    p.add_argument("--delta",type=float,default=.01); p.add_argument("--beta",type=int,default=6)
    p.add_argument("--max-states",type=int,default=10000)
    p.add_argument("--selection",choices=["paper","diverse"],default="diverse")
    a=p.parse_args(); inst=load_instance(a.instance)
    methods=["lp","nf"] if a.method=="both" else [a.method]
    results=[]
    for method in methods:
        t0=time.perf_counter()
        result=solve_adp(inst,ADPConfig(a.kappa,a.eta,a.delta,a.beta,method,a.max_states,a.selection))
        elapsed=time.perf_counter()-t0
        results.append({"method":method,"objective":result.objective,"upper_bound":result.upper_bound,
          "lower_bound":result.lower_bound,"gap":result.gap,"runtime_seconds":round(elapsed,4),
          "explored_states":result.explored_states,"pruned_states":result.pruned_states,
          "schedule":schedule_timeline(inst,result.schedule),"trace":result.trace})
    print(json.dumps({"instance":a.instance,"selection_strategy":a.selection,"comparison":results},indent=2))
if __name__=="__main__": main()
