"""Create a repeatable cohort request and save its provenance, using operator auth."""
import argparse
import json
from pathlib import Path
from uuid import uuid4
import requests
from backend.settings import Settings


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',required=True)
    parser.add_argument('--count',type=int,default=2,choices=range(1,17))
    parser.add_argument('--mode',choices=['mirror','immortal'],default='mirror')
    parser.add_argument('--name-prefix',default='QRAT branch')
    parser.add_argument('--request-id',default=None,help='Reuse this ID only to retry an identical request')
    parser.add_argument('--base-url',default='http://127.0.0.1:8000')
    parser.add_argument('--output',type=Path,default=None)
    args=parser.parse_args();settings=Settings();request_id=args.request_id or uuid4().hex
    response=requests.post(args.base_url.rstrip('/')+'/api/specimens/'+args.parent+'/clones',
        headers={'Authorization':'Bearer '+settings.api_token.get_secret_value()},
        json={'request_id':request_id,'count':args.count,'mode':args.mode,'name_prefix':args.name_prefix},timeout=30)
    if not response.ok:
        raise SystemExit('Clone request rejected (HTTP '+str(response.status_code)+'). Inspect authenticated API prerequisites. Request ID: '+request_id)
    output=args.output or settings.storage/'cohorts'/(request_id+'.json')
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(response.json(),indent=2),encoding='utf-8')
    print('Cohort provenance saved:',output)


if __name__=='__main__':main()
