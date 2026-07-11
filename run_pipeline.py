from src.pipeline import run_pipeline

if __name__ == "__main__":
    stats = run_pipeline()
    print("StayLens pipeline complete")
    for key, value in stats.items():
        print(f"{key}: {value}")
