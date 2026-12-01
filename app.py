import streamlit as st
import pandas as pd
from wafer_adp.io import load_instance
from wafer_adp.adp import solve_adp
from wafer_adp.models import ADPConfig
from wafer_adp.reporting import schedule_timeline

st.set_page_config(page_title="Wafer-lot ADP model comparison",layout="wide")
st.title("Wafer-lot scheduling — LP vs Network-Flow ADP")
st.caption("Runs both upper-bound models on the same instance and reports lot processing timestamps.")
instance_path=st.text_input("Instance JSON", "data/instance_24_chambers.json")
a,b,c,d=st.columns(4)
with a: kappa=st.number_input("κ — states retained",1,500,50)
with b: eta=st.slider("η — value interpolation",0.0,1.0,0.2,0.05)
with c: delta=st.number_input("δ — relative gap threshold",0.0,1.0,0.01)
with d: selection=st.selectbox("State selection",["diverse","paper"])
if st.button("Run both models",type="primary"):
    try:
        inst=load_instance(instance_path)
        results=[]
        for method in ["lp","nf"]:
            with st.spinner(f"Running {method.upper()} model..."):
                res=solve_adp(inst,ADPConfig(int(kappa),float(eta),float(delta),6,method,10000,selection))
            results.append((method,res,schedule_timeline(inst,res.schedule)))
        st.subheader("Performance comparison")
        st.dataframe(pd.DataFrame([{"Model":m.upper(),"Objective / LB":r.lower_bound,"Upper bound":r.upper_bound,
            "Relative gap":f"{r.gap:.2%}","States explored":r.explored_states,"States pruned":r.pruned_states}
            for m,r,_ in results]),use_container_width=True)
        for method,res,timeline in results:
            st.subheader(f"{method.upper()} model schedule")
            st.metric("Runtime-independent feasible objective",res.lower_bound)
            st.dataframe(pd.DataFrame(timeline),use_container_width=True)
            st.subheader(f"{method.upper()} ADP stage trace")
            st.dataframe(pd.DataFrame(res.trace),use_container_width=True)
    except Exception as e:
        st.error(str(e))
