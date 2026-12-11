"""Verify exported specimen history and optional raw hardware records offline."""
import argparse
from collections import Counter
import json
from verification.hashing import verify_chain,file_hash
from verification.branch import verify_bundle


def main():
    p=argparse.ArgumentParser();p.add_argument('--events');p.add_argument('--raw');p.add_argument('--sha256');p.add_argument('--bundle');args=p.parse_args()
    if args.bundle:
        report=verify_bundle(json.load(open(args.bundle)))
        print(json.dumps(report,indent=2))
        if not report['valid']:raise SystemExit(1)
    if args.events:
        data=json.load(open(args.events));report=verify_chain(data['events'] if isinstance(data,dict) else data)
        print(json.dumps(report,indent=2))
        if not report['valid']:raise SystemExit(1)
    if args.raw:
        data=json.load(open(args.raw));memory=data['memory_qn_to_q0']
        assert data['source']=='ibm-hardware' and len(memory)==data['shots']
        assert dict(Counter(memory))==data['counts']
        actual=file_hash(args.raw)
        if args.sha256:assert actual==args.sha256,'Raw result hash mismatch'
        print(json.dumps({'record_consistent':True,'job_id':data['job_id'],'sha256':actual,
                          'authenticity_note':'Hash consistency is not independent proof of hardware origin. Compare the IBM job in your account.'},indent=2))
    if not args.events and not args.raw and not args.bundle:p.error('Supply --events, --raw or --bundle')


if __name__=='__main__':main()
