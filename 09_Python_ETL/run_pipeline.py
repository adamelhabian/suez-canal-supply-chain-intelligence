import subprocess, sys
steps = [
    [sys.executable, "09_Python_ETL/transform_silver.py"],
    [sys.executable, "09_Python_ETL/build_gold_and_sql.py"],
    [sys.executable, "09_Python_ETL/load_gold_to_pg.py"]
]
for cmd in steps:
    print("Running:", " ".join(cmd))
    res = subprocess.run(cmd, check=True)
print("Full pipeline completed successfully!")
