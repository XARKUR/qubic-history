#!/usr/bin/env python3
"""Build AI-ready static indexes (llms.txt, ai/*) and SQLite + FTS5 databases from qubic-history."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

# Qubic Epoch 128 started 2024-09-25T12:00:00Z (7-day epochs, exact anchor matching QubicTime).
EPOCH_ANCHOR = 128
EPOCH_ANCHOR_UTC = datetime(2024, 9, 25, 12, 0, 0, tzinfo=UTC)
STATUS_LABELS = {
    2: "voting",
    3: "approved",
    4: "no_quorum",
    5: "canceled",
    6: "rejected",
}
TRANSFER_AMOUNT_RE = re.compile(r"send\s+([\d,'’_\s]+)\s*\$?QUBIC", re.IGNORECASE)


def epoch_range_iso(epoch: int) -> tuple[str, str]:
    start = EPOCH_ANCHOR_UTC + timedelta(days=7 * (epoch - EPOCH_ANCHOR))
    end = start + timedelta(days=7)
    return start.strftime("%Y-%m-%dT%H:%M:%SZ"), end.strftime("%Y-%m-%dT%H:%M:%SZ")


def safe_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
        return num if num == num else None
    except (TypeError, ValueError):
        return None


def safe_int(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def extract_requested_qubic(options: list[dict[str, Any]]) -> int | None:
    amounts: list[int] = []
    for opt in options:
        title = str(opt.get("title") or "")
        match = TRANSFER_AMOUNT_RE.search(title)
        if match:
            digits = re.sub(r"[^\d]", "", match.group(1))
            if digits:
                amounts.append(int(digits))
    return max(amounts) if amounts else None


def load_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def json_pretty(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def collect_archive_data(repo_dir: Path) -> dict[str, Any]:
    epochs_dir = repo_dir / "epochs"
    epoch_nums = sorted(int(p.name) for p in epochs_dir.iterdir() if p.is_dir() and p.name.isdigit())

    events_payload = load_json(repo_dir / "events" / "events.json") or {}
    special_events_raw = events_payload.get("events") if isinstance(events_payload, dict) else []
    special_events: list[dict[str, Any]] = []
    special_by_epoch: dict[int, list[dict[str, Any]]] = {}
    for ev in special_events_raw or []:
        if not isinstance(ev, dict):
            continue
        date_str = str(ev.get("date") or "").strip()
        ev_epoch = safe_int(ev.get("epoch"))
        if ev_epoch is None and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_str):
            dt = datetime.fromisoformat(f"{date_str}T12:00:00+00:00")
            ev_epoch = EPOCH_ANCHOR + int((dt - EPOCH_ANCHOR_UTC).total_seconds() // (7 * 86400))
        row = {
            "epoch": ev_epoch,
            "date": date_str,
            "title": str(ev.get("title") or "").strip(),
            "category": str(ev.get("category") or "").strip(),
            "summary": str(ev.get("summary") or "").strip(),
            "url": str(ev.get("url") or "").strip() or None,
        }
        special_events.append(row)
        if ev_epoch is not None:
            special_by_epoch.setdefault(ev_epoch, []).append(row)

    epochs_summary: list[dict[str, Any]] = []
    proposals_flat: list[dict[str, Any]] = []
    proposal_docs: list[dict[str, Any]] = []
    ipos_flat: list[dict[str, Any]] = []
    qearn_rows: list[dict[str, Any]] = []
    mining_rows: list[dict[str, Any]] = []
    price_rows: list[dict[str, Any]] = []
    ballot_files: list[tuple[int, Path]] = []

    for ep in epoch_nums:
        ep_dir = epochs_dir / str(ep)
        starts_at, ends_at = epoch_range_iso(ep)

        # Price
        price_doc = load_json(ep_dir / "price" / "market.json")
        price_close = None
        price_avg = None
        if isinstance(price_doc, dict):
            price_open = safe_float(price_doc.get("openPrice"))
            price_high = safe_float(price_doc.get("highPrice"))
            price_low = safe_float(price_doc.get("lowPrice"))
            price_close = safe_float(price_doc.get("closePrice"))
            price_avg = safe_float(price_doc.get("averagePrice"))
            price_rows.append(
                {
                    "epoch": ep,
                    "startsAt": price_doc.get("startsAt") or starts_at,
                    "endsAt": price_doc.get("endsAt") or ends_at,
                    "openUsd": price_open,
                    "highUsd": price_high,
                    "lowUsd": price_low,
                    "closeUsd": price_close,
                    "averageUsd": price_avg,
                    "sampleCount": safe_int(price_doc.get("sampleCount")) or 0,
                    "coverage": safe_float(price_doc.get("coverage")),
                    "source": str(price_doc.get("source") or ""),
                    "status": str(price_doc.get("status") or ""),
                }
            )

        # QEarn
        qearn_doc = load_json(ep_dir / "qearn" / "snapshot.json")
        qearn_locked = None
        qearn_current_locked = None
        qearn_status = None
        qearn_yield = None
        if isinstance(qearn_doc, dict):
            qearn_locked = safe_int(qearn_doc.get("lockedAmount"))
            qearn_current_locked = safe_int(qearn_doc.get("currentLockedAmount"))
            qearn_status = str(qearn_doc.get("status") or "")
            qearn_yield = safe_float(qearn_doc.get("yield"))
            qearn_rows.append(
                {
                    "epoch": ep,
                    "status": qearn_status,
                    "lockedAmount": qearn_locked,
                    "currentLockedAmount": qearn_current_locked,
                    "bonusAmount": safe_int(qearn_doc.get("bonusAmount")),
                    "currentBonusAmount": safe_int(qearn_doc.get("currentBonusAmount")),
                    "earlyUnlockedAmount": safe_int(qearn_doc.get("earlyUnlockedAmount")),
                    "rewardedAmount": safe_int(qearn_doc.get("rewardedAmount")),
                    "burnedAmount": safe_int(qearn_doc.get("burnedAmount")),
                    "yield": qearn_yield,
                    "unlockEpoch": safe_int(qearn_doc.get("unlockEpoch")),
                    "unlockTime": str(qearn_doc.get("unlockTime") or ""),
                }
            )

        # Mining
        mining_doc = load_json(ep_dir / "mining" / "snapshot.json")
        mining_solutions = None
        mining_miners = None
        if isinstance(mining_doc, dict):
            net = mining_doc.get("network") if isinstance(mining_doc.get("network"), dict) else {}
            mining_solutions = safe_int(net.get("totalSolutions"))
            mining_miners = safe_int(net.get("activeMiners"))
            mining_rows.append(
                {
                    "epoch": ep,
                    "activeMiners": mining_miners,
                    "totalSolutions": mining_solutions,
                    "solutionsPerHour": safe_int(net.get("solutionsPerHour")),
                    "averageScore": safe_float(net.get("averageScore")),
                    "bestScore": safe_int(net.get("bestScore")),
                    "miningPhase": str(net.get("miningPhase") or ""),
                }
            )

        # IPOs
        ipo_count = 0
        auctions_path = ep_dir / "ipo" / "auctions.jsonl"
        contracts_doc = load_json(ep_dir / "ipo" / "contracts.json")
        if auctions_path.is_file():
            for line in auctions_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                contract = row.get("contract") if isinstance(row.get("contract"), dict) else {}
                auction = row.get("auction") if isinstance(row.get("auction"), dict) else {}
                ipo_count += 1
                ipos_flat.append(
                    {
                        "epoch": ep,
                        "contractIndex": safe_int(contract.get("contractIndex")),
                        "name": str(contract.get("name") or ""),
                        "address": str(contract.get("address") or ""),
                        "status": str(auction.get("status") or contract.get("detailStatus") or ""),
                        "bidCount": safe_int(auction.get("bidCount")) or 0,
                        "uniqueBidderCount": safe_int(auction.get("uniqueBidderCount")) or 0,
                        "totalBidValue": str(auction.get("totalBidValue") or "0"),
                        "avgBidValue": str(auction.get("avgBidValue") or "0"),
                        "minBidValue": str(auction.get("minBidValue") or "0"),
                        "maxBidValue": str(auction.get("maxBidValue") or "0"),
                        "sourceUrl": contract.get("sourceUrl"),
                    }
                )
        elif isinstance(contracts_doc, list):
            for contract in contracts_doc:
                if not isinstance(contract, dict):
                    continue
                ipo_count += 1
                ipos_flat.append(
                    {
                        "epoch": ep,
                        "contractIndex": safe_int(contract.get("contractIndex")),
                        "name": str(contract.get("name") or ""),
                        "address": str(contract.get("address") or ""),
                        "status": str(contract.get("detailStatus") or ""),
                        "bidCount": 0,
                        "uniqueBidderCount": 0,
                        "totalBidValue": "0",
                        "avgBidValue": "0",
                        "minBidValue": "0",
                        "maxBidValue": "0",
                        "sourceUrl": contract.get("sourceUrl"),
                    }
                )

        # Proposals & documents
        prop_history = load_json(ep_dir / "proposals" / "history.json")
        doc_manifest = load_json(ep_dir / "proposals" / "documents" / "manifest.json")
        doc_by_url: dict[str, dict[str, Any]] = {}
        doc_by_idx: dict[int, dict[str, Any]] = {}
        if isinstance(doc_manifest, dict):
            for entry in doc_manifest.get("documents", []):
                if not isinstance(entry, dict):
                    continue
                canonical_url = str(entry.get("canonicalUrl") or "").strip()
                p_idx = safe_int(entry.get("proposalIndex"))
                archive_path = entry.get("archivePath")
                rel_doc_path = f"epochs/{ep}/proposals/documents/{archive_path}" if archive_path else None
                if canonical_url:
                    doc_by_url[canonical_url] = {**entry, "_relPath": rel_doc_path}
                if p_idx is not None and p_idx not in doc_by_idx:
                    doc_by_idx[p_idx] = {**entry, "_relPath": rel_doc_path}
                if entry.get("status") == "saved" and archive_path:
                    doc_file = ep_dir / "proposals" / "documents" / archive_path
                    if doc_file.is_file():
                        proposal_docs.append(
                            {
                                "epoch": ep,
                                "proposalIndex": p_idx,
                                "title": str(entry.get("title") or "").strip(),
                                "canonicalUrl": canonical_url,
                                "archivePath": rel_doc_path,
                                "sha256": str(entry.get("sha256") or ""),
                                "content": doc_file.read_text(encoding="utf-8", errors="replace"),
                            }
                        )

        ballots_path = ep_dir / "proposals" / "ballots.jsonl"
        if ballots_path.is_file() and ballots_path.stat().st_size > 0:
            ballot_files.append((ep, ballots_path))

        ep_proposals = prop_history.get("proposals") if isinstance(prop_history, dict) else []
        prop_count = 0
        prop_approved = 0
        prop_rejected = 0
        if isinstance(ep_proposals, list):
            for pr in ep_proposals:
                if not isinstance(pr, dict):
                    continue
                prop_count += 1
                st = safe_int(pr.get("status")) or 0
                if st == 3:
                    prop_approved += 1
                elif st in {4, 5, 6}:
                    prop_rejected += 1
                opts = pr.get("options") if isinstance(pr.get("options"), list) else []
                winning_opt = max(opts, key=lambda o: safe_int(o.get("votes")) or 0) if opts else None
                url = str(pr.get("url") or "").strip()
                p_idx = safe_int(pr.get("proposalIndex"))
                matched_doc = doc_by_url.get(url) or (doc_by_idx.get(p_idx) if p_idx is not None else None)
                proposals_flat.append(
                    {
                        "epoch": ep,
                        "proposalId": str(pr.get("proposalId") or ""),
                        "proposalIndex": p_idx,
                        "title": str(pr.get("title") or "").strip(),
                        "proposalType": str(pr.get("proposalType") or ""),
                        "status": st,
                        "statusLabel": STATUS_LABELS.get(st, "unknown"),
                        "totalVotes": safe_int(pr.get("totalVotes")) or 0,
                        "hasVotes": bool(pr.get("hasVotes")),
                        "proposerIdentity": str(pr.get("proposerIdentity") or ""),
                        "published": str(pr.get("published") or ""),
                        "requestedQubic": extract_requested_qubic(opts),
                        "winningOption": str(winning_opt.get("title") or "") if winning_opt else None,
                        "options": [
                            {
                                "title": str(o.get("title") or ""),
                                "votes": safe_int(o.get("votes")) or 0,
                                "percentage": safe_float(o.get("percentage")) or 0.0,
                            }
                            for o in opts
                            if isinstance(o, dict)
                        ],
                        "url": url,
                        "docPath": matched_doc.get("_relPath") if matched_doc else None,
                        "docSha256": matched_doc.get("sha256") if matched_doc else None,
                    }
                )

        epochs_summary.append(
            {
                "epoch": ep,
                "startsAt": starts_at,
                "endsAt": ends_at,
                "priceCloseUsd": price_close,
                "priceAvgUsd": price_avg,
                "proposalCount": prop_count,
                "proposalsApproved": prop_approved,
                "proposalsRejected": prop_rejected,
                "ipoCount": ipo_count,
                "qearnLockedQUs": qearn_locked,
                "qearnCurrentLockedQUs": qearn_current_locked,
                "qearnStatus": qearn_status,
                "qearnYield": qearn_yield,
                "miningTotalSolutions": mining_solutions,
                "miningActiveMiners": mining_miners,
                "specialEventCount": len(special_by_epoch.get(ep, [])),
            }
        )

    return {
        "epochs": epochs_summary,
        "proposals": proposals_flat,
        "proposalDocs": proposal_docs,
        "ipos": ipos_flat,
        "qearn": qearn_rows,
        "mining": mining_rows,
        "prices": price_rows,
        "specialEvents": special_events,
        "ballotFiles": ballot_files,
    }


def build_sqlite(
    db_path: Path,
    data: dict[str, Any],
    *,
    include_ballots: bool,
    generated_at: str,
) -> dict[str, int]:
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode = OFF")
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA page_size = 4096")

    conn.executescript(
        """
        CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE epochs (
            epoch INTEGER PRIMARY KEY,
            starts_at TEXT NOT NULL,
            ends_at TEXT NOT NULL,
            price_close_usd REAL,
            price_avg_usd REAL,
            proposal_count INTEGER NOT NULL,
            proposals_approved INTEGER NOT NULL,
            proposals_rejected INTEGER NOT NULL,
            ipo_count INTEGER NOT NULL,
            qearn_locked_qus INTEGER,
            qearn_current_locked_qus INTEGER,
            qearn_status TEXT,
            qearn_yield REAL,
            mining_total_solutions INTEGER,
            mining_active_miners INTEGER,
            special_event_count INTEGER NOT NULL
        );

        CREATE TABLE proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            epoch INTEGER NOT NULL,
            proposal_id TEXT NOT NULL,
            proposal_index INTEGER,
            title TEXT NOT NULL,
            proposal_type TEXT NOT NULL,
            status INTEGER NOT NULL,
            status_label TEXT NOT NULL,
            total_votes INTEGER NOT NULL,
            has_votes INTEGER NOT NULL,
            proposer_identity TEXT NOT NULL,
            published TEXT NOT NULL,
            requested_qubic INTEGER,
            winning_option TEXT,
            url TEXT NOT NULL,
            doc_path TEXT,
            doc_sha256 TEXT
        );
        CREATE INDEX idx_proposals_epoch ON proposals(epoch);
        CREATE INDEX idx_proposals_status ON proposals(status);
        CREATE INDEX idx_proposals_proposer ON proposals(proposer_identity);

        CREATE TABLE proposal_options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proposal_row_id INTEGER NOT NULL REFERENCES proposals(id),
            option_index INTEGER NOT NULL,
            title TEXT NOT NULL,
            votes INTEGER NOT NULL,
            percentage REAL NOT NULL
        );
        CREATE INDEX idx_proposal_options_pid ON proposal_options(proposal_row_id);

        CREATE TABLE proposal_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            epoch INTEGER NOT NULL,
            proposal_index INTEGER,
            title TEXT NOT NULL,
            canonical_url TEXT NOT NULL,
            archive_path TEXT NOT NULL,
            sha256 TEXT NOT NULL,
            content TEXT NOT NULL
        );
        CREATE INDEX idx_proposal_documents_epoch ON proposal_documents(epoch, proposal_index);

        CREATE VIRTUAL TABLE proposal_docs_fts USING fts5(
            title,
            content,
            epoch UNINDEXED,
            proposal_index UNINDEXED,
            doc_id UNINDEXED,
            tokenize = 'porter unicode61'
        );

        CREATE TABLE ipos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            epoch INTEGER NOT NULL,
            contract_index INTEGER,
            name TEXT NOT NULL,
            address TEXT NOT NULL,
            status TEXT NOT NULL,
            bid_count INTEGER NOT NULL,
            unique_bidder_count INTEGER NOT NULL,
            total_bid_value TEXT NOT NULL,
            avg_bid_value TEXT NOT NULL,
            min_bid_value TEXT NOT NULL,
            max_bid_value TEXT NOT NULL,
            source_url TEXT
        );
        CREATE INDEX idx_ipos_epoch ON ipos(epoch);

        CREATE TABLE qearn_epochs (
            epoch INTEGER PRIMARY KEY,
            status TEXT NOT NULL,
            locked_amount INTEGER,
            current_locked_amount INTEGER,
            bonus_amount INTEGER,
            current_bonus_amount INTEGER,
            early_unlocked_amount INTEGER,
            rewarded_amount INTEGER,
            burned_amount INTEGER,
            yield REAL,
            unlock_epoch INTEGER,
            unlock_time TEXT
        );

        CREATE TABLE mining_epochs (
            epoch INTEGER PRIMARY KEY,
            active_miners INTEGER,
            total_solutions INTEGER,
            solutions_per_hour INTEGER,
            average_score REAL,
            best_score INTEGER,
            mining_phase TEXT
        );

        CREATE TABLE prices (
            epoch INTEGER PRIMARY KEY,
            starts_at TEXT NOT NULL,
            ends_at TEXT NOT NULL,
            open_usd REAL,
            high_usd REAL,
            low_usd REAL,
            close_usd REAL,
            average_usd REAL,
            sample_count INTEGER NOT NULL,
            coverage REAL,
            source TEXT NOT NULL,
            status TEXT NOT NULL
        );

        CREATE TABLE special_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            epoch INTEGER,
            date TEXT NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            summary TEXT NOT NULL,
            url TEXT
        );
        CREATE INDEX idx_special_events_epoch ON special_events(epoch);

        CREATE VIRTUAL TABLE special_events_fts USING fts5(
            title,
            summary,
            category,
            date UNINDEXED,
            event_id UNINDEXED,
            tokenize = 'porter unicode61'
        );
        """
    )

    if include_ballots:
        conn.executescript(
            """
            CREATE TABLE proposal_ballots (
                epoch INTEGER NOT NULL,
                proposal_id TEXT NOT NULL,
                proposal_index INTEGER,
                computor_id TEXT NOT NULL,
                vote INTEGER NOT NULL,
                vote_tick INTEGER NOT NULL
            );
            """
        )

    with conn:
        conn.executemany(
            """
            INSERT INTO epochs VALUES (
                :epoch, :startsAt, :endsAt, :priceCloseUsd, :priceAvgUsd,
                :proposalCount, :proposalsApproved, :proposalsRejected, :ipoCount,
                :qearnLockedQUs, :qearnCurrentLockedQUs, :qearnStatus, :qearnYield,
                :miningTotalSolutions, :miningActiveMiners, :specialEventCount
            )
            """,
            data["epochs"],
        )

        for pr in data["proposals"]:
            cur = conn.execute(
                """
                INSERT INTO proposals (
                    epoch, proposal_id, proposal_index, title, proposal_type,
                    status, status_label, total_votes, has_votes, proposer_identity,
                    published, requested_qubic, winning_option, url, doc_path, doc_sha256
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pr["epoch"],
                    pr["proposalId"],
                    pr["proposalIndex"],
                    pr["title"],
                    pr["proposalType"],
                    pr["status"],
                    pr["statusLabel"],
                    pr["totalVotes"],
                    1 if pr["hasVotes"] else 0,
                    pr["proposerIdentity"],
                    pr["published"],
                    pr["requestedQubic"],
                    pr["winningOption"],
                    pr["url"],
                    pr["docPath"],
                    pr["docSha256"],
                ),
            )
            pid = cur.lastrowid
            conn.executemany(
                "INSERT INTO proposal_options (proposal_row_id, option_index, title, votes, percentage) VALUES (?, ?, ?, ?, ?)",
                [
                    (pid, idx, opt["title"], opt["votes"], opt["percentage"])
                    for idx, opt in enumerate(pr["options"])
                ],
            )

        for doc in data["proposalDocs"]:
            cur = conn.execute(
                """
                INSERT INTO proposal_documents (epoch, proposal_index, title, canonical_url, archive_path, sha256, content)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["epoch"],
                    doc["proposalIndex"],
                    doc["title"],
                    doc["canonicalUrl"],
                    doc["archivePath"],
                    doc["sha256"],
                    doc["content"],
                ),
            )
            doc_id = cur.lastrowid
            conn.execute(
                "INSERT INTO proposal_docs_fts (title, content, epoch, proposal_index, doc_id) VALUES (?, ?, ?, ?, ?)",
                (doc["title"], doc["content"], doc["epoch"], doc["proposalIndex"], doc_id),
            )

        conn.executemany(
            """
            INSERT INTO ipos (
                epoch, contract_index, name, address, status,
                bid_count, unique_bidder_count, total_bid_value,
                avg_bid_value, min_bid_value, max_bid_value, source_url
            ) VALUES (
                :epoch, :contractIndex, :name, :address, :status,
                :bidCount, :uniqueBidderCount, :totalBidValue,
                :avgBidValue, :minBidValue, :maxBidValue, :sourceUrl
            )
            """,
            data["ipos"],
        )

        conn.executemany(
            """
            INSERT INTO qearn_epochs VALUES (
                :epoch, :status, :lockedAmount, :currentLockedAmount,
                :bonusAmount, :currentBonusAmount, :earlyUnlockedAmount,
                :rewardedAmount, :burnedAmount, :yield, :unlockEpoch, :unlockTime
            )
            """,
            data["qearn"],
        )

        conn.executemany(
            """
            INSERT INTO mining_epochs VALUES (
                :epoch, :activeMiners, :totalSolutions, :solutionsPerHour,
                :averageScore, :bestScore, :miningPhase
            )
            """,
            data["mining"],
        )

        conn.executemany(
            """
            INSERT INTO prices VALUES (
                :epoch, :startsAt, :endsAt, :openUsd, :highUsd, :lowUsd,
                :closeUsd, :averageUsd, :sampleCount, :coverage, :source, :status
            )
            """,
            data["prices"],
        )

        for ev in data["specialEvents"]:
            cur = conn.execute(
                "INSERT INTO special_events (epoch, date, title, category, summary, url) VALUES (?, ?, ?, ?, ?, ?)",
                (ev["epoch"], ev["date"], ev["title"], ev["category"], ev["summary"], ev["url"]),
            )
            ev_id = cur.lastrowid
            conn.execute(
                "INSERT INTO special_events_fts (title, summary, category, date, event_id) VALUES (?, ?, ?, ?, ?)",
                (ev["title"], ev["summary"], ev["category"], ev["date"], ev_id),
            )

        ballots_count = 0
        if include_ballots:
            batch: list[tuple[Any, ...]] = []
            for ep, bpath in data["ballotFiles"]:
                with bpath.open("r", encoding="utf-8") as handle:
                    for line in handle:
                        line = line.strip()
                        if not line:
                            continue
                        row = json.loads(line)
                        batch.append(
                            (
                                safe_int(row.get("epoch")) or ep,
                                str(row.get("proposalId") or ""),
                                safe_int(row.get("proposalIndex")),
                                str(row.get("computorId") or ""),
                                safe_int(row.get("vote")) or 0,
                                safe_int(row.get("voteTick")) or 0,
                            )
                        )
                        if len(batch) >= 10_000:
                            conn.executemany(
                                "INSERT INTO proposal_ballots VALUES (?, ?, ?, ?, ?, ?)",
                                batch,
                            )
                            ballots_count += len(batch)
                            batch.clear()
            if batch:
                conn.executemany("INSERT INTO proposal_ballots VALUES (?, ?, ?, ?, ?, ?)", batch)
                ballots_count += len(batch)
            conn.execute("CREATE INDEX idx_ballots_computor ON proposal_ballots(computor_id, epoch)")
            conn.execute("CREATE INDEX idx_ballots_proposal ON proposal_ballots(epoch, proposal_index)")

        epochs_list = [e["epoch"] for e in data["epochs"]]
        meta_rows = [
            ("schemaVersion", "qools-ai-sqlite-v1"),
            ("variant", "full" if include_ballots else "lite"),
            ("generatedAt", generated_at),
            ("minEpoch", str(min(epochs_list)) if epochs_list else "0"),
            ("maxEpoch", str(max(epochs_list)) if epochs_list else "0"),
            ("epochCount", str(len(epochs_list))),
            ("proposalCount", str(len(data["proposals"]))),
            ("proposalDocCount", str(len(data["proposalDocs"]))),
            ("ballotCount", str(ballots_count)),
            ("ipoCount", str(len(data["ipos"]))),
            ("specialEventCount", str(len(data["specialEvents"]))),
        ]
        conn.executemany("INSERT INTO meta VALUES (?, ?)", meta_rows)

    conn.execute("VACUUM")
    conn.close()
    return {"ballots": ballots_count}


def write_static_ai_files(repo_dir: Path, data: dict[str, Any], *, generated_at: str) -> dict[str, Any]:
    ai_dir = repo_dir / "ai"
    ai_dir.mkdir(parents=True, exist_ok=True)

    epochs_list = [e["epoch"] for e in data["epochs"]]
    min_ep = min(epochs_list) if epochs_list else 0
    max_ep = max(epochs_list) if epochs_list else 0
    prop_epochs = sorted({p["epoch"] for p in data["proposals"]})
    min_prop_ep = prop_epochs[0] if prop_epochs else 0
    max_prop_ep = prop_epochs[-1] if prop_epochs else 0

    proposals_jsonl = "\n".join(json_compact(row) for row in data["proposals"]) + "\n"
    epochs_summary_json = json_pretty(
        {
            "schemaVersion": "qools-ai-index-v1",
            "generatedAt": generated_at,
            "minEpoch": min_ep,
            "maxEpoch": max_ep,
            "epochCount": len(data["epochs"]),
            "epochs": data["epochs"],
        }
    )
    ipos_json = json_pretty(
        {
            "schemaVersion": "qools-ai-index-v1",
            "generatedAt": generated_at,
            "count": len(data["ipos"]),
            "ipos": data["ipos"],
        }
    )

    static_files = {
        "ai/epochs-summary.json": epochs_summary_json.encode("utf-8"),
        "ai/proposals.jsonl": proposals_jsonl.encode("utf-8"),
        "ai/ipos.json": ipos_json.encode("utf-8"),
    }
    manifest_files: dict[str, dict[str, Any]] = {}
    for rel, raw in static_files.items():
        (repo_dir / rel).write_bytes(raw)
        manifest_files[rel] = {"sha256": sha256_bytes(raw), "sizeBytes": len(raw)}

    manifest_obj = {
        "schemaVersion": "qools-ai-index-v1",
        "repository": "XARKUR/qubic-history",
        "generatedAt": generated_at,
        "coverage": {
            "epochs": {"min": min_ep, "max": max_ep, "count": len(epochs_list)},
            "proposals": {
                "minEpoch": min_prop_ep,
                "maxEpoch": max_prop_ep,
                "count": len(data["proposals"]),
                "documents": len(data["proposalDocs"]),
            },
            "ipos": {"count": len(data["ipos"])},
            "qearn": {"epochs": len(data["qearn"])},
            "prices": {"epochs": len(data["prices"])},
            "mining": {"epochs": len(data["mining"])},
            "specialEvents": {"count": len(data["specialEvents"])},
        },
        "files": manifest_files,
        "sqliteReleases": {
            "tag": "ai-index",
            "liteUrl": "https://github.com/XARKUR/qubic-history/releases/download/ai-index/qubic-history-lite.sqlite.gz",
            "fullUrl": "https://github.com/XARKUR/qubic-history/releases/download/ai-index/qubic-history-full.sqlite.gz",
            "manifestUrl": "https://github.com/XARKUR/qubic-history/releases/download/ai-index/ai-release-manifest.json",
        },
    }
    (ai_dir / "manifest.json").write_text(json_pretty(manifest_obj), encoding="utf-8")

    llms_txt = f"""# Qubic History Archive (XARKUR/qubic-history)

> Public, SHA-256 verified on-chain history archive for the Qubic network, maintained by Qools (`https://www.qools.org`). Covers Epochs {min_ep} through {max_ep}.

## Fast AI Entry Points (Compact Static Files)

Fetch these small files first instead of scanning individual `epochs/{{epoch}}/` directories:

- [AI Index Manifest](https://raw.githubusercontent.com/XARKUR/qubic-history/main/ai/manifest.json): Coverage ranges, counts, checksums, and SQLite release URLs.
- [Epoch Summary Table](https://raw.githubusercontent.com/XARKUR/qubic-history/main/ai/epochs-summary.json): One row per Epoch ({len(epochs_list)} epochs) with dates, QUBIC USD price, proposal counts, IPO counts, QEarn lock/yield metrics, and mining stats.
- [All Governance Proposals (JSONL)](https://raw.githubusercontent.com/XARKUR/qubic-history/main/ai/proposals.jsonl): {len(data["proposals"])} proposals (Epochs {min_prop_ep}–{max_prop_ep}) with titles, vote totals, option breakdowns, requested QUBIC amounts, statuses (`3`=approved, `4`=no_quorum, `5`=canceled, `6`=rejected), and links to archived Markdown documents (`docPath`).
- [All Contract IPOs](https://raw.githubusercontent.com/XARKUR/qubic-history/main/ai/ipos.json): {len(data["ipos"])} smart contract IPO auctions with bid counts, unique bidders, and clearing values.
- [Special Protocol Events](https://raw.githubusercontent.com/XARKUR/qubic-history/main/events/events.json): {len(data["specialEvents"])} curated major Qubic network milestones (halvings, Oracle Machines, mining transitions).

## Embedded SQLite + FTS5 Knowledge Base (GitHub Release `ai-index`)

Automatically rebuilt on every archive update:

- **Lite DB** (all tables + FTS5 full-text search across {len(data["proposalDocs"])} archived proposal Markdown documents, without per-computor ballots):
  `https://github.com/XARKUR/qubic-history/releases/download/ai-index/qubic-history-lite.sqlite.gz`
- **Full DB** (same as Lite + complete `proposal_ballots` table indexed by `computor_id` and `epoch` for voting-behavior queries):
  `https://github.com/XARKUR/qubic-history/releases/download/ai-index/qubic-history-full.sqlite.gz`
- **Release Checksums**:
  `https://github.com/XARKUR/qubic-history/releases/download/ai-index/ai-release-manifest.json`

## Raw Per-Epoch Archive (`qubic-history-v2`)

Every archived Epoch under `epochs/{{epoch}}/` has a SHA-256 `manifest.json` covering:
- `proposals/history.json`, `proposals/raw.json`, `proposals/ballots.jsonl`, `proposals/documents/`
- `ipo/contracts.json`, `ipo/auctions.jsonl`, `ipo/documents/`
- `qearn/snapshot.json`, `qearn/unlocks.jsonl`
- `mining/snapshot.json`, `mining/hashrate.json`
- `price/market.json`

## Conventions

- Keep `Epoch` untranslated.
- Use `QUs` for base Qubic units (`1 QUBIC = 1 QU`, integers).
- Status codes: `2`=voting, `3`=approved, `4`=no_quorum, `5`=canceled, `6`=rejected.
"""
    (repo_dir / "llms.txt").write_text(llms_txt, encoding="utf-8")
    return manifest_obj


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AI index files and SQLite+FTS5 knowledge bases.")
    parser.add_argument("--repo-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--out-sqlite-dir", type=Path, default=None, help="Output directory for SQLite artifacts.")
    parser.add_argument("--skip-static", action="store_true", help="Skip updating llms.txt and ai/*.json in repo.")
    args = parser.parse_args()

    generated_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    data = collect_archive_data(args.repo_dir)

    summary: dict[str, Any] = {
        "generatedAt": generated_at,
        "epochs": len(data["epochs"]),
        "proposals": len(data["proposals"]),
        "proposalDocs": len(data["proposalDocs"]),
        "ipos": len(data["ipos"]),
        "qearn": len(data["qearn"]),
        "mining": len(data["mining"]),
        "prices": len(data["prices"]),
        "specialEvents": len(data["specialEvents"]),
    }

    if not args.skip_static:
        write_static_ai_files(args.repo_dir, data, generated_at=generated_at)

    if args.out_sqlite_dir is not None:
        out_dir: Path = args.out_sqlite_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        lite_path = out_dir / "qubic-history-lite.sqlite"
        full_path = out_dir / "qubic-history-full.sqlite"
        build_sqlite(lite_path, data, include_ballots=False, generated_at=generated_at)
        full_stats = build_sqlite(full_path, data, include_ballots=True, generated_at=generated_at)

        artifacts: dict[str, dict[str, Any]] = {}
        for sqlite_file in (lite_path, full_path):
            raw_bytes = sqlite_file.read_bytes()
            gz_path = sqlite_file.with_suffix(".sqlite.gz")
            gz_bytes = gzip.compress(raw_bytes, compresslevel=9, mtime=0)
            gz_path.write_bytes(gz_bytes)
            artifacts[sqlite_file.name] = {
                "sha256": sha256_bytes(raw_bytes),
                "sizeBytes": len(raw_bytes),
            }
            artifacts[gz_path.name] = {
                "sha256": sha256_bytes(gz_bytes),
                "sizeBytes": len(gz_bytes),
            }

        release_manifest = {
            "schemaVersion": "qools-ai-sqlite-v1",
            "repository": "XARKUR/qubic-history",
            "tag": "ai-index",
            "generatedAt": generated_at,
            "counts": {**summary, "ballots": full_stats["ballots"]},
            "artifacts": artifacts,
        }
        (out_dir / "ai-release-manifest.json").write_text(json_pretty(release_manifest), encoding="utf-8")
        summary["sqlite"] = {
            "ballots": full_stats["ballots"],
            "artifacts": {k: v["sizeBytes"] for k, v in artifacts.items()},
        }

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
