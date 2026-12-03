"""Cost and speed report (course tool, adapted to Hartwell House).

    python -m twenty.report --runs 20

How this game uses the model: the CODE decides every answer, hint, score and
ending; the model only writes the Landlady's line around each answer. So one
scripted room investigation is:

    18 questions  -> 18 paid model calls (one Landlady line each)
    1 hint        ->  0 calls (the whisper is a predefined clue)
    1 final guess ->  0 calls (checked by code; the line is scripted)

20 moves, 18 paid calls per game. It plays against a throw-away database in a
temporary folder, never your real one, and saves the report in reports/.
"""
import argparse
import csv
import math
import statistics
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from twenty import accounts, db, game, llm, rules, settings
from twenty.meter import Call, meter

# Every question must be understood by the answer table (rules.ATTRIBUTES) and must
# not name an object, otherwise it is not counted and the model is not called.
QUESTIONS = [
    "Is it alive?",
    "Is it made of metal?",
    "Is it made of wood?",
    "Is it made of glass?",
    "Can you hold it in one hand?",
    "Is it bigger than a person?",
    "Does it make a sound?",
    "Does it play music?",
    "Is it electric?",
    "Does it hang on a wall?",
    "Does it stand on the floor?",
    "Is it fragile?",
    "Is it valuable?",
    "Does it have a face?",
    "Does it move?",
    "Is it older than 100 years?",
    "Does it give light?",
    "Can people write in it?",
]
BEFORE_HINT = 10
PAID_CALLS_PER_GAME = len(QUESTIONS)
PROJECT_ROOT = settings.ROOT.parent


@dataclass
class Move:
    action: str
    seconds: float
    calls: list[Call]


@dataclass
class Run:
    secret: str
    status: str
    moves: list[Move]

    @property
    def calls(self) -> list[Call]:
        return [call for move in self.moves for call in move.calls]

    @property
    def seconds(self) -> float:
        return sum(move.seconds for move in self.moves)


def script(secret_name: str) -> list[dict]:
    asks = [{"action": "ask", "text": text} for text in QUESTIONS]
    return asks[:BEFORE_HINT] + [{"action": "hint"}] + asks[BEFORE_HINT:] + [{"action": "guess", "text": secret_name}]


def play_game(conn, player, secret_id: str) -> Run:
    view = game.create_game(conn, player, abandon_existing=True)
    # Put the chosen object in the Foyer so every object gets measured.
    with db.transaction(conn):
        conn.execute(
            "UPDATE room_progress SET secret_id = ? WHERE room_id = 'foyer' AND game_id = (SELECT id FROM games WHERE public_id = ?)",
            (secret_id, view["id"]),
        )
    moves = []
    for turn in script(rules.BY_ID[secret_id]["name"]):
        first = len(meter.calls)
        started = time.perf_counter()
        if turn["action"] == "ask":
            view = game.ask(conn, player, view["id"], turn["text"])
        elif turn["action"] == "hint":
            view = game.hint(conn, player, view["id"], True)
        else:
            view = game.guess(conn, player, view["id"], turn["text"])
        moves.append(Move(turn["action"], time.perf_counter() - started, meter.calls[first:]))
    solved = view["last"] and view["last"].get("correct")
    return Run(secret_id, "won" if solved else "lost", moves)


def cost(calls: list[Call], price: dict | None) -> float | None:
    if price is None:
        return None
    return (sum(call.input_tokens for call in calls) * price["input"]
            + sum(call.output_tokens for call in calls) * price["output"]) / 1_000_000


def percentile(values: list[float], share: int) -> float:
    ordered = sorted(values)
    return ordered[max(math.ceil(share / 100 * len(ordered)), 1) - 1]


def spread(values: list[float]) -> dict:
    if not values:
        return {"average": 0.0, "p50": 0.0, "p95": 0.0, "max": 0.0}
    return {"average": statistics.mean(values), "p50": percentile(values, 50),
            "p95": percentile(values, 95), "max": max(values)}


def summarize(runs: list[Run], price: dict | None, failures: int = 0) -> dict:
    calls = [call for run in runs for call in run.calls]
    model_moves = [move for run in runs for move in run.moves if move.calls]
    costs = [cost(run.calls, price) for run in runs]
    return {
        "games": len(runs),
        "won": sum(run.status == "won" for run in runs),
        "game_seconds": spread([run.seconds for run in runs]),
        "move_seconds": spread([move.seconds for move in model_moves]),
        "call_seconds": spread([call.seconds for call in calls]),
        "calls_per_game": statistics.mean(len(run.calls) for run in runs),
        "retries": sum(max(len(move.calls) - 1, 0) for move in model_moves),
        "failures": failures,
        "input_tokens": statistics.mean(sum(call.input_tokens for call in run.calls) for run in runs),
        "output_tokens": statistics.mean(sum(call.output_tokens for call in run.calls) for run in runs),
        "game_cost": None if price is None else spread(costs),
        "total_cost": None if price is None else sum(costs),
    }


def money(value: float | None) -> str:
    return "n/a" if value is None else f"${value:.5f}"


def render(summary: dict, price: dict | None, model: str) -> str:
    rows = [("Game (20 moves)", "game_seconds"), ("Model move", "move_seconds"), ("Model call", "call_seconds")]
    lines = [
        "# Hartwell House (Twenty Questions): cost and speed report",
        "",
        f"Model: {model}. Date: {datetime.now():%Y-%m-%d %H:%M}. Games played: {summary['games']} ({summary['won']} solved). "
        "Each game is one room investigation with a fixed script: 18 questions, 1 hint and a final correct guess (20 moves).",
        "",
        "In this game the code decides every answer, the hint and the guess; the model only writes the Landlady's "
        f"line for each question, so a game makes {PAID_CALLS_PER_GAME} paid model calls (the hint and the guess are free).",
        "",
        "## Latency (seconds)",
        "",
        "| What | Average | Median | 95th percentile | Slowest |",
        "|---|---|---|---|---|",
    ]
    for label, key in rows:
        item = summary[key]
        lines.append(f"| {label} | {item['average']:.2f} | {item['p50']:.2f} | {item['p95']:.2f} | {item['max']:.2f} |")
    lines += [
        "",
        "## Tokens and calls (average per game)",
        "",
        f"- Model calls: {summary['calls_per_game']:.1f}",
        f"- Input tokens: {summary['input_tokens']:.0f}",
        f"- Output tokens: {summary['output_tokens']:.0f}",
        f"- Retries after an unreadable reply (all games): {summary['retries']}",
        f"- Failed calls, replaced by a scripted line (all games): {summary['failures']}",
        "",
        "## Cost (USD)",
        "",
    ]
    if price is None:
        lines.append("Cost not calculated: set OPENAI_PRICE_INPUT_PER_M and OPENAI_PRICE_OUTPUT_PER_M in .env "
                     "(dollars per million tokens, from OpenAI's pricing page).")
    else:
        item = summary["game_cost"]
        lines += [
            f"Prices used: ${price['input']} per million input tokens, ${price['output']} per million output tokens.",
            "",
            "| What | Average | Median | 95th percentile | Most expensive |",
            "|---|---|---|---|---|",
            f"| One game | {money(item['average'])} | {money(item['p50'])} | {money(item['p95'])} | {money(item['max'])} |",
            "",
            f"Total for {summary['games']} games: {money(summary['total_cost'])}",
        ]
    return "\n".join(lines) + "\n"


def write_csv(path, runs: list[Run], price: dict | None) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["game", "secret", "status", "moves", "calls", "input_tokens", "output_tokens",
                         "seconds", "cost_usd"])
        for number, run in enumerate(runs, 1):
            calls = run.calls
            spent = cost(calls, price)
            writer.writerow([number, run.secret, run.status, len(run.moves), len(calls),
                             sum(call.input_tokens for call in calls), sum(call.output_tokens for call in calls),
                             f"{run.seconds:.2f}", "" if spent is None else f"{spent:.6f}"])


def runs_arg(text: str) -> int:
    value = int(text)
    if not 1 <= value <= 100:
        raise argparse.ArgumentTypeError("--runs must be from 1 to 100")
    return value


def main(argv: list[str] | None = None, out_dir: Path | None = None) -> Path | None:
    parser = argparse.ArgumentParser(prog="python -m twenty.report")
    parser.add_argument("--runs", type=runs_arg, default=20)
    parser.add_argument("--yes", action="store_true")
    options = parser.parse_args(argv)
    ai = settings.openai_settings()
    if not ai:
        raise RuntimeError("Set OPENAI_API_KEY (and AI_ENABLED=1) in .env before running the report.")
    model = ai["model"]
    price = settings.prices()
    print(f"This plays {options.runs} games with {model}: about {options.runs * PAID_CALLS_PER_GAME} paid model calls.")
    if not options.yes and input("Continue? (y/n) ").strip().lower() != "y":
        return None

    # One tiny test call first: if the model cannot be reached, stop with the real reason
    # instead of silently measuring the scripted fallback lines.
    try:
        llm.ask("Reply with the single word OK.", "Connection test.")
    except llm.AIUnavailable as error:
        raise RuntimeError(f"The model could not be reached, so no report was made.\nReason: {error}\n"
                           "Check: pip install -r requirements.txt (langchain-openai), your OPENAI_API_KEY, "
                           "your OpenAI credit, and OPENAI_MODEL.")
    meter.calls.clear()
    meter.failures = 0

    settings.EVENT_CHANCE = 0.0   # random encounters would interrupt the fixed script
    game.USE_AI = True
    runs: list[Run] = []
    with tempfile.TemporaryDirectory() as tmp:
        conn = db.connect(str(Path(tmp) / "report.sqlite3"))
        accounts.register(conn, "report_bot", "report@example.invalid", "report1234", "report1234")
        player = conn.execute("SELECT * FROM players WHERE username = 'report_bot'").fetchone()
        for number in range(1, options.runs + 1):
            secret_id = rules.SECRETS[(number - 1) % len(rules.SECRETS)]["id"]
            failed_before = meter.failures
            try:
                run = play_game(conn, player, secret_id)
            except Exception as error:
                print(f"Game {number} stopped: {error}")
                break
            runs.append(run)
            note = f" ({meter.failures - failed_before} calls FAILED - check your key and credit)" if meter.failures > failed_before else ""
            print(f"Game {number}/{options.runs} ({secret_id}): {run.status}, {len(run.calls)} calls, {run.seconds:.1f}s{note}")
        conn.close()
    if not runs:
        return None
    if not any(run.calls for run in runs):
        raise RuntimeError(f"No model call succeeded ({meter.failures} failed), so no report was saved. "
                           "Check your key, credit and model name.")
    text = render(summarize(runs, price, meter.failures), price, model)
    folder = out_dir or PROJECT_ROOT / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    md = folder / f"cost_report_{stamp}.md"
    md.write_text(text, encoding="utf-8", newline="\n")
    write_csv(folder / f"cost_report_{stamp}.csv", runs, price)
    print("\n" + text)
    print(f"Saved in {folder}")
    return md


def run() -> None:
    try:
        main()
    except RuntimeError as error:
        print(error)
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")


if __name__ == "__main__":
    run()
