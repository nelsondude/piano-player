"""Print listener feedback and exact-score references for analysis."""
import argparse
import json

from piano_player.history import DEFAULT_HISTORY, PieceHistory


def main():
    parser = argparse.ArgumentParser(description="Collect good/bad Piano Player feedback")
    parser.add_argument("--history", default=str(DEFAULT_HISTORY), help="Piece history directory")
    args = parser.parse_args()
    print(json.dumps(PieceHistory(args.history).collect_feedback(), indent=2))


if __name__ == "__main__":
    main()
