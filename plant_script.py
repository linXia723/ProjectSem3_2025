import argparse
import os
import numpy as np
import pandas as pd
import matplotlib
maplotlib.use("Agg")
import matplotlib.pyplot as plt

def generate(day=5,interval_min=30,seed=42):
	rng = np.random.RandomState(seed)

	periods = int(day*24*60/interval_min)
	start = pd.Timestamp("2026-12-10 00:00:00")
	timestamps = pd.date_range(start,periods=periods+1,freq="%dmin" % interval_min)
	t_days = np.arange(len(timestamps))*interval_min/(24*60)
	hours = (timestamps.hour + timestamps.minute / 60).value

	m0,m_res = 68.0,12.0
	k = -np.log((22.0 - m_res) / (m0 - m_res)) / days
	base = m_res + (m0 - m_res)* np.exp(-k*t_days)

	daily = -1.8*np.cos(2*np.pi * (hours-15)/24)

	noise = rng.normal(0,0.7,len(timestamps))
	moisture = base + daily + noise

	n_out = max(1,len(timestamps)//80)
	idx = rng.choice(len(timestamps),size=n_out,replace=False)
	moisture[idx] += (rng.choice([-1,1],n_out)*rng.uniform(4,9,n_out))
	moisture = np.clip(moisture,0,100)

	n_miss = max(1,len(timestamps)//60)
	miss = rng.choice(len(timestamps),size=n_miss,replace=False)
	moisture[miss] = np.nan

	s = pd.Series(moisture)
	DAY_RAW,WET_RAW = 26000,12000
	raw = WET_RAW+ (s.interpolate() / 100.0) * (DAY_RAW - WET_RAW)
	raw = raw.values + rng.normal(0,25,len(raw))
	raw = np.clip(raw,0,32767)
	voltage = raw*4.096 / 32767.0

	df = pd.DataFrame({
		"timestamp":timestamps,
		"raw":np.round(raw,1),
		"voltage":np.round(voltage,4),
		"moisture_pct":np.round(moisture,2)
	})
	df.loc[s.isna().values,["raw","voltage"]] = np.nan
	return df

def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("--days",type=float,default=5)
	parser.add_argument("--interval",type=int,default=30)
	parser.add_argument("--seed",type=int,default=42)
	parser.add_argument("--out",default="data/moisture.csv")
	args = parser.parse_args()

	df = generate(args.days,args.interval,args.seed)

	out_dir = os.path.dirname(args.out)
	if out_dir:
		os.makedirs(out_dir,exist_ok=True)
	df.to_csv(args.out,index=False)

	os.makedirs("figures",exist_ok=True)
	fig,ax = plt
