"""Only the generated answer is sent to stdout."""
from infer import Advisor
import argparse
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--adapter',required=True)
    p.add_argument('--initial',action='store_true',help='Use the earlier SFT instruction.')
    p.add_argument('--calibrated',action='store_true',help='Use the calibrated two- or three-sentence instruction.')
    p.add_argument('question')
    args=p.parse_args()
    print(Advisor(args.adapter,transfer=not args.initial,calibrated=args.calibrated)(args.question))
