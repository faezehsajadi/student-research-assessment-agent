"""Command-line entry point for the local review workflow."""
import argparse
from pathlib import Path
from .agent import review
from .reporting import save_reports

def main():
    p=argparse.ArgumentParser(description="Review a research project locally without executing student code.")
    p.add_argument("--submission",type=Path,required=True)
    p.add_argument("--rubric",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--ollama-model",help="Optional verified offline model already running locally")
    p.add_argument("--allow-local-ai",action="store_true",help="Explicitly authorize excerpt processing by verified offline local model")
    a=p.parse_args()
    if a.ollama_model and not a.allow_local_ai:
        p.error("--ollama-model requires --allow-local-ai")
    if a.output.resolve().is_relative_to(a.submission.resolve()):
        p.error("Keep reports outside the original submission folder")
    try:
        r=review(a.submission,a.rubric,a.ollama_model)
        save_reports(r,a.output)
    except (OSError,ValueError) as e:
        p.error(str(e))
    print("Draft review saved:",a.output/"review.html")
    print("Findings:",r["counts"])
    return 0
if __name__=="__main__":
    raise SystemExit(main())
