"""Fictional test fixture generator. The review agent never executes this file."""
import csv
import sys
writer=csv.writer(sys.stdout,lineterminator="\n")
writer.writerow(["case_id","run_id","passed"])
for i in range(1,21):
    writer.writerow([f"case-{i:02d}","synthetic-run-01","true" if i<=18 else "false"])
