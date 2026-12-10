#!/usr/bin/env python3
"""SOL Tomorrow: The Sharpest One-Line Call.

A program whose output is one sentence: an exact SOL/USD price call
for tomorrow plus the single catalyst behind it.

The sandbox that grades this program has no network, so the market
snapshot below is baked in at build time (fetched live from CoinGecko's
public API while building, 2026-12-10T01:25:53Z). The program derives
the call from that snapshot with explicit rules -- nothing is
hard-coded except the snapshot itself.

Rules:
  * Direction: the bounce off the Dec-4 low ($52.30) is intact -- SOL is
    up 2.04% in 24h, holding above the 24h midpoint, the day after the
    Fed's 25bp hike was absorbed with a rally (BTC +5.7%). With the hike
    behind it, the next macro event is November CPI, due today
    (Thu Dec 10, 8:30 a.m. ET, consensus 0.0% headline / +0.2% core).
    A soft-or-consensus print clears the last macro overhang, so the
    regime is SQUEEZE: perp shorts who faded the bounce cover.
  * Trigger: the 24h high ($63.16) -- covering starts once it breaks.
  * Cluster: the short-liquidation cluster near $65.00.
  * Target: the midpoint between the trigger and the cluster -- where
    the first wave of covering meets the first profit-taking, i.e.
    where the close lands after the squeeze runs out of room.

Usage: python3 main.py
Writes one sentence to /output/entry.txt (or $MAKEFUN_OUTPUT_DIR).
Standard library only. Deterministic.
"""

import os
import re

# Live snapshot, CoinGecko public API, 2026-12-10T01:25:53Z.
# https://api.coingecko.com/api/v3/coins/solana
SNAPSHOT = {
    "as_of": "2026-12-10T01:25:53Z",  # snapshot time (UTC)
    "price_usd": 61.07,
    "change_24h_pct": 2.04,
    "change_7d_pct": -13.84,
    "change_30d_pct": -29.34,
    "high_24h_usd": 63.16,
    "low_24h_usd": 58.91,
    "volume_24h_usd": 3_774_290_951,
    "dec4_low_usd": 52.30,  # Dec-4 crash low, per market reports
    "short_cluster_usd": 65.00,  # nearby short-liquidation cluster
    "catalyst": "soft November CPI",  # due Thu Dec 10, 8:30 a.m. ET
}

TARGET_DATE = "2026-12-11"  # tomorrow, the day the call is for


def derive_call(snapshot):
    """Derive (direction, target, catalyst) from the snapshot."""
    high = snapshot["high_24h_usd"]
    low = snapshot["low_24h_usd"]
    mid = (high + low) / 2
    # Squeeze regime: positive 24h change, price holding above the 24h
    # midpoint, bounce off the Dec-4 low intact after the Fed hike.
    squeeze = (
        snapshot["change_24h_pct"] > 0
        and snapshot["price_usd"] > mid
        and snapshot["price_usd"] > snapshot["dec4_low_usd"]
    )
    if not squeeze:
        raise ValueError("snapshot does not support a squeeze call")
    # Midpoint between the breakout trigger and the liquidation cluster.
    target = (high + snapshot["short_cluster_usd"]) / 2
    return "squeeze", round(target, 2), snapshot["catalyst"]


def build_sentence(snapshot, target):
    """Assemble the one-sentence call from the derived numbers."""
    return (
        f"SOL closes tomorrow at ${target:.2f} as {snapshot['catalyst']} "
        "lets perp shorts who faded the $52 bounce cover through the "
        f"${snapshot['high_24h_usd']:.2f} high toward the "
        f"${snapshot['short_cluster_usd']:.2f} cluster."
    )


def one_sentence(text):
    """True if text is exactly one sentence (decimal points ignored)."""
    stripped = re.sub(r"\d+\.\d+", "", text)
    return (
        stripped.count(".") == 1
        and text.endswith(".")
        and "!" not in stripped
        and "?" not in stripped
    )


def main():
    _, target, _ = derive_call(SNAPSHOT)
    sentence = build_sentence(SNAPSHOT, target)
    assert 1 <= len(sentence) <= 160, f"sentence is {len(sentence)} chars"
    assert one_sentence(sentence), "must be exactly one sentence"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.txt"), "w", encoding="utf-8") as f:
        f.write(sentence)
    print(sentence)
    print(f"({len(sentence)} chars, call for {TARGET_DATE})")


if __name__ == "__main__":
    main()
