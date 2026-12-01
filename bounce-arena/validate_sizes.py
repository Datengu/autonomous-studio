"""Independent 100-seed validation of baseline and shortlisted geometries."""
import itertools,json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import size_study as s
CONFIGS=((600,1/12),(600,.14),(500,.14),(500,.17))
def task(args):
    s.SEEDS=range(2000,2100)
    return s.study_pair(args)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(task,[(w,r,p) for w,r in CONFIGS for p in s.PAIRS]))
    summaries=[]
    for w,r in CONFIGS:
        s.WIDTHS=(w,);s.RATIOS=(r,)
        summaries.extend(s.summarize(results))
    Path('geometry-validation.json').write_text(json.dumps({'seeds':list(range(2000,2100)),'summaries':summaries,'results':results},indent=2)+'\n')
    for x in summaries:print(json.dumps(x),flush=True)
