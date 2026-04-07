import argparse, subprocess, sys

def main():
    parser = argparse.ArgumentParser(description="Run full private credit pipeline")
    parser.add_argument("--user-agent", required=True)
    parser.add_argument("--mode", choices=["test", "full"], default="full")
    args = parser.parse_args()

    ua = args.user_agent
    mode = args.mode

    steps = [
        ["python", "scripts/run_bdc_universe.py", "--user-agent", ua],
        ["python", "scripts/run_downloader.py",   "--user-agent", ua, "--mode", mode],
        ["python", "scripts/run_ixbrl_parser.py", "--user-agent", ua, "--mode", mode],
        ["python", "scripts/run_preprocessor.py", "--mode", mode],
        ["python", "scripts/run_ixbrl_pipeline.py"],
    ]

    for step in steps:
        print(f"\n--- {' '.join(step)} ---")
        subprocess.run(step, check=True)

if __name__ == "__main__":
    main()