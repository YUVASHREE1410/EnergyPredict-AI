import argparse

from energypredict.data import build_hourly_dataset
from energypredict.training import train_models


def main():
    parser = argparse.ArgumentParser(description="EnergyPredict AI data and model commands")
    parser.add_argument("command", choices=["preprocess", "train"])
    parser.add_argument("--rebuild-data", action="store_true")
    args = parser.parse_args()
    if args.command == "preprocess":
        hourly = build_hourly_dataset()
        print(f"Saved {len(hourly):,} hourly observations to data\\processed\\hourly_consumption.csv")
        print(f"Range: {hourly.index.min()} through {hourly.index.max()}")
    else:
        result = train_models(rebuild_data=args.rebuild_data)
        print(f"Selected model: {result['selected_model']}")
        print(f"Test metrics: {result['selected_test']}")
        print(f"Recursive 24-hour test metrics: {result['recursive_24h_test']}")
        print(f"Saved results to reports\\evaluation.json")


if __name__ == "__main__":
    main()
