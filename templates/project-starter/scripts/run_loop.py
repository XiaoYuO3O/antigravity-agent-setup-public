#!/usr/bin/env python3
"""Five-Layer Engineering Loop Engine template (Ch.4: Verify -> Decide -> Repair).

Implements all 4 deterministic stopping conditions:
  1. PASS                : defects list is empty (checked FIRST before any repair!)
  2. HANDOFF_MAX_ITERS   : reached max_iters without passing
  3. HANDOFF_TIME_BUDGET : elapsed seconds exceeded time_budget_sec
  4. HANDOFF_NO_PROGRESS : identical defect signature repeated for no_progress_limit rounds

Writes all 3 mandatory audit files into state_dir:
  1. runs.jsonl      : one JSON line per round (defects, count, elapsed, status)
  2. checkpoint.json : resumable latest state
  3. loop_handoff.md : human-readable handoff separating Failed, Blocked, and Unverified items

Usage:
    # Run built-in 4-ending fake worker self-tests (zero API cost):
    python run_loop.py --selftest

    # Use as a Python library with any verifier + worker callable:
    from run_loop import LoopConfig, run_repair_loop
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

VerifierFn = Callable[[], list[str]]
WorkerFn = Callable[[list[str], int], Optional[dict[str, str]]]


@dataclass
class LoopConfig:
    max_iters: int = 5
    time_budget_sec: float = 600.0
    no_progress_limit: int = 2
    state_dir: Path = field(default_factory=lambda: Path(".loop_state"))
    task_name: str = "generic-task"


@dataclass
class LoopResult:
    status: str  # PASS | HANDOFF_MAX_ITERS | HANDOFF_TIME_BUDGET | HANDOFF_NO_PROGRESS | HANDOFF_BLOCKED
    rounds: int
    worker_calls: int
    final_defects: list[str]
    elapsed_sec: float
    blocked_reason: str | None = None
    runs_file: Path | None = None
    checkpoint_file: Path | None = None
    handoff_file: Path | None = None


def _defect_signature(defects: list[str]) -> str:
    canonical = "\n".join(sorted(d.strip() for d in defects))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def _write_handoff_md(
    path: Path,
    task_name: str,
    status: str,
    rounds: int,
    elapsed_sec: float,
    defects: list[str],
    blocked_reason: str | None,
) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        f"# Loop 交接單：{task_name}",
        "",
        f"- **停止狀態**：`{status}`",
        f"- **執行輪數**：`{rounds}`",
        f"- **累計耗時**：`{elapsed_sec:.2f}s`",
        f"- **更新時間**：`{ts}`",
        "",
        "## ❌ 失敗／待修項目（Failed — 程式或 Agent 可修）",
    ]
    if defects and not blocked_reason:
        for i, d in enumerate(defects, start=1):
            lines.append(f"{i}. {d}")
    else:
        lines.append("- 無")

    lines.extend([
        "",
        "## ⏸️ 受阻／等外部條件（Blocked — 需人類或外部資源解鎖）",
    ])
    if blocked_reason:
        lines.append(f"- **受阻原因**：{blocked_reason}")
        if defects:
            lines.append("- **受阻時殘留缺陷**：")
            for d in defects:
                lines.append(f"  - {d}")
    else:
        lines.append("- 無")

    lines.extend([
        "",
        "## 🧪 未驗證項目（Unverified — 尚未經獨立軟檢核／實測）",
    ])
    if status == "PASS":
        lines.append("- 硬檢核已全部通過；若 `rubric.md` 含軟檢核條目，請另交獨立唯讀審查子代理（`rubric-grader`）驗證。")
    else:
        lines.append("- 硬檢核尚未完全通過，軟檢核與最終發布驗證待缺陷排除後再執行。")

    lines.extend([
        "",
        "## 🎯 建議接續動作",
        "- 若為 `PASS`：可直接進入獨立唯讀審查（`rubric-grader`）或收工。",
        "- 若為 `HANDOFF_NO_PROGRESS` / `HANDOFF_MAX_ITERS`：請人類檢視 `runs.jsonl` 缺陷軌跡，判斷是規格不清、工具缺少或需調整提示詞層級。",
        "- 若為 `HANDOFF_BLOCKED`：排除外部等待條件後，依 `checkpoint.json` 續跑。",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")


def run_repair_loop(
    verifier: VerifierFn,
    worker: WorkerFn,
    config: LoopConfig,
    clock: Callable[[], float] = time.monotonic,
) -> LoopResult:
    """Execute Verify -> Decide -> Repair loop with 4 stopping conditions and 3 audit files."""
    config.state_dir.mkdir(parents=True, exist_ok=True)
    runs_file = config.state_dir / "runs.jsonl"
    checkpoint_file = config.state_dir / "checkpoint.json"
    handoff_file = config.state_dir / "loop_handoff.md"
    # Start fresh audit stream for this run
    runs_file.write_text("", encoding="utf-8")

    start_time = clock()
    signatures: list[str] = []
    worker_calls = 0
    rounds = 0
    blocked_reason: str | None = None
    status = "HANDOFF_MAX_ITERS"
    defects: list[str] = []

    while True:
        # 1. VERIFY FIRST (never spend worker tokens if already passing)
        defects = list(verifier())
        rounds += 1
        elapsed = clock() - start_time
        sig = _defect_signature(defects)
        signatures.append(sig)

        # 2. DECIDE (4 hard stopping rules)
        if len(defects) == 0:
            status = "PASS"
        elif elapsed > config.time_budget_sec:
            status = "HANDOFF_TIME_BUDGET"
        elif (
            config.no_progress_limit >= 2
            and len(signatures) >= config.no_progress_limit
            and len(set(signatures[-config.no_progress_limit:])) == 1
        ):
            status = "HANDOFF_NO_PROGRESS"
        elif worker_calls >= config.max_iters:
            status = "HANDOFF_MAX_ITERS"
        else:
            status = "CONTINUE"

        record = {
            "round": rounds,
            "worker_calls": worker_calls,
            "defect_count": len(defects),
            "signature": sig,
            "defects": defects,
            "elapsed_sec": round(elapsed, 4),
            "decision": status,
        }
        with runs_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

        checkpoint_file.write_text(
            json.dumps(
                {
                    "task_name": config.task_name,
                    "round": rounds,
                    "worker_calls": worker_calls,
                    "status": status,
                    "defect_count": len(defects),
                    "last_signature": sig,
                    "elapsed_sec": round(elapsed, 4),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        if status != "CONTINUE":
            break

        # 3. REPAIR (invoke worker for one round)
        worker_calls += 1
        worker_meta = worker(defects, worker_calls)
        if isinstance(worker_meta, dict) and worker_meta.get("blocked"):
            blocked_reason = str(worker_meta["blocked"])
            status = "HANDOFF_BLOCKED"
            elapsed_blocked = clock() - start_time
            with runs_file.open("a", encoding="utf-8") as fh:
                fh.write(
                    json.dumps(
                        {
                            "round": rounds,
                            "worker_calls": worker_calls,
                            "defect_count": len(defects),
                            "signature": sig,
                            "defects": defects,
                            "elapsed_sec": round(elapsed_blocked, 4),
                            "decision": status,
                            "blocked_reason": blocked_reason,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
            checkpoint_file.write_text(
                json.dumps(
                    {
                        "task_name": config.task_name,
                        "round": rounds,
                        "worker_calls": worker_calls,
                        "status": status,
                        "defect_count": len(defects),
                        "last_signature": sig,
                        "blocked_reason": blocked_reason,
                        "elapsed_sec": round(elapsed_blocked, 4),
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            break

    elapsed_final = clock() - start_time
    _write_handoff_md(
        path=handoff_file,
        task_name=config.task_name,
        status=status,
        rounds=rounds,
        elapsed_sec=elapsed_final,
        defects=defects,
        blocked_reason=blocked_reason,
    )
    return LoopResult(
        status=status,
        rounds=rounds,
        worker_calls=worker_calls,
        final_defects=defects,
        elapsed_sec=elapsed_final,
        blocked_reason=blocked_reason,
        runs_file=runs_file,
        checkpoint_file=checkpoint_file,
        handoff_file=handoff_file,
    )


def run_selftest() -> int:
    """Verify all core endings using fake workers before connecting any real LLM."""
    with tempfile.TemporaryDirectory(prefix="loop_selftest_") as tmp:
        root = Path(tmp)

        # Case 1: Already passing -> PASS with 0 worker calls
        r0 = run_repair_loop(
            verifier=lambda: [],
            worker=lambda d, i: None,
            config=LoopConfig(max_iters=5, state_dir=root / "c0", task_name="already-passing"),
        )
        assert r0.status == "PASS" and r0.worker_calls == 0, f"Case 0 failed: {r0}"

        # Case 2: Converging (5 -> 3 -> 2 -> 0 -> PASS)
        seq_conv = [
            ["d1", "d2", "d3", "d4", "d5"],
            ["d1", "d2", "d3"],
            ["d1", "d2"],
            [],
        ]
        idx_conv = {"i": 0}

        def v_conv() -> list[str]:
            out = seq_conv[min(idx_conv["i"], len(seq_conv) - 1)]
            idx_conv["i"] += 1
            return out

        r1 = run_repair_loop(
            verifier=v_conv,
            worker=lambda d, i: None,
            config=LoopConfig(max_iters=5, state_dir=root / "c1", task_name="converging"),
        )
        assert r1.status == "PASS" and r1.worker_calls == 3, f"Case 1 failed: {r1}"

        # Case 3: Stuck (5 -> 5 -> HANDOFF_NO_PROGRESS)
        r2 = run_repair_loop(
            verifier=lambda: ["same-a", "same-b"],
            worker=lambda d, i: None,
            config=LoopConfig(max_iters=5, no_progress_limit=2, state_dir=root / "c2", task_name="stuck"),
        )
        assert r2.status == "HANDOFF_NO_PROGRESS" and r2.worker_calls == 1, f"Case 2 failed: {r2}"

        # Case 4: Oscillating (3 <-> 4 -> HANDOFF_MAX_ITERS)
        osc_i = {"i": 0}

        def v_osc() -> list[str]:
            osc_i["i"] += 1
            return ["a", "b", "c"] if osc_i["i"] % 2 == 1 else ["a", "b", "c", "d"]

        r3 = run_repair_loop(
            verifier=v_osc,
            worker=lambda d, i: None,
            config=LoopConfig(max_iters=5, no_progress_limit=2, state_dir=root / "c3", task_name="oscillating"),
        )
        assert r3.status == "HANDOFF_MAX_ITERS" and r3.worker_calls == 5, f"Case 3 failed: {r3}"

        # Case 5: Time budget exceeded -> HANDOFF_TIME_BUDGET
        fake_now = {"t": 0.0}

        def fake_clock() -> float:
            val = fake_now["t"]
            fake_now["t"] += 100.0
            return val

        r4 = run_repair_loop(
            verifier=lambda: [f"err-{fake_now['t']}"],
            worker=lambda d, i: None,
            config=LoopConfig(max_iters=5, time_budget_sec=150.0, state_dir=root / "c4", task_name="timeout"),
            clock=fake_clock,
        )
        assert r4.status == "HANDOFF_TIME_BUDGET", f"Case 4 failed: {r4}"

        # Verify 3 audit files exist
        for res in (r0, r1, r2, r3, r4):
            assert res.runs_file and res.runs_file.is_file()
            assert res.checkpoint_file and res.checkpoint_file.is_file()
            assert res.handoff_file and res.handoff_file.is_file()

    print("[PASS] run_loop.py 假工人五種情境自檢全數通過（0-call PASS / 收斂 / 無進展 / 振盪上限 / 超時）。")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Five-Layer Engineering repair loop engine")
    parser.add_argument("--selftest", action="store_true", help="Run built-in fake worker self-tests")
    args = parser.parse_args()

    if args.selftest:
        return run_selftest()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
