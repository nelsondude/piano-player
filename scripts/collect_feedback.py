"""Print listener feedback and exact-score references for analysis."""
import argparse
import json

from piano_player.history import DEFAULT_HISTORY, PieceHistory


def main():
    parser = argparse.ArgumentParser(description="Collect good/bad Piano Player feedback")
    parser.add_argument("--history", default=str(DEFAULT_HISTORY), help="Piece history directory")
    parser.add_argument("--piece", help="Inspect one PP-… song reference")
    args = parser.parse_args()
    history = PieceHistory(args.history)
    result = history.inspect(args.piece) if args.piece else history.collect_feedback()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
