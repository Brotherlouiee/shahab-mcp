from __future__ import annotations
import argparse,os
from .profile import load_profile
from .server import run_stdio

def main():
    parser=argparse.ArgumentParser(description="Read-only public bank MCP Core")
    parser.add_argument("--profile",default=os.environ.get("SHAHAB_BANK_PROFILE"),help="Path to config/bank_profile.json")
    args=parser.parse_args()
    if not args.profile:parser.error("--profile or SHAHAB_BANK_PROFILE is required")
    run_stdio(load_profile(args.profile))
