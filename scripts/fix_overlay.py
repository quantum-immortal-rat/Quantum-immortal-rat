from pathlib import Path
p=Path(__file__).resolve().parents[1]/'frontend/src/main.tsx'
s=p.read_text(encoding='utf-8')
s=s.replace('viewBox="0 0 1 1" preserveAspectRatio="xMidYMid meet"','viewBox={`0 0 ${video.current?.videoWidth||1280} ${video.current?.videoHeight||720}`} preserveAspectRatio="xMidYMid meet"')
s=s.replace('cx={p.x} cy={p.y} r=".005"','cx={p.x*(video.current?.videoWidth||1280)} cy={p.y*(video.current?.videoHeight||720)} r="5"')
s=s.replace('overlay&&frame&&<svg','overlay&&measuredFrame&&<svg').replace('Object.entries(frame.landmarks).map','Object.entries(measuredFrame.landmarks).map')
s=s.replace("{pose||mode==='immortal'?visiblePoints:'—'}","{pose?visiblePoints:'—'}")
p.write_text(s,encoding='utf-8')
