"""
SQLiteBackend: default persistent backend -- zero external dependencies.

``action``, ``agent_ids``, ``context`` and ``environment_stats`` are stored
as JSON text (see records._encoding). Enum actions are stored as their
``.value``; reads return that value, not the Enum object.
"""
from __future__ import annotations

import sqlite3

from evoploy.records import _encoding
from evoploy.records.backends.base import StorageBackend
from evoploy.records.schema import PlayerRecord, RealisationLog


class SQLiteBackend(StorageBackend):
    def __init__(self, path: str = "simulation.db"):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS player_records (
                player_id TEXT, generation INTEGER, realisation_id TEXT,
                action TEXT, raw_payoff REAL, utility REAL,
                agent_ids TEXT, context TEXT
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS realisation_logs (
                realisation_id TEXT PRIMARY KEY, generation INTEGER,
                generation_seed INTEGER, dynamics_seed INTEGER,
                agent_ids TEXT, environment_stats TEXT
            )
            """
        )
        self.conn.commit()

    # ------------------------------------------------------------------ inserts
    def insert_player_record(self, record: PlayerRecord) -> None:
        self.conn.execute(
            "INSERT INTO player_records VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record.player_id,
                record.generation,
                record.realisation_id,
                _encoding.dumps(record.action),
                record.raw_payoff,
                record.utility,
                _encoding.dumps(record.agent_ids),
                _encoding.dumps(record.context),
            ),
        )
        self.conn.commit()

    def insert_realisation_log(self, log: RealisationLog) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO realisation_logs VALUES (?, ?, ?, ?, ?, ?)",
            (
                log.realisation_id,
                log.generation,
                log.generation_seed,
                log.dynamics_seed,
                _encoding.dumps(log.agent_ids),
                _encoding.dumps(log.environment_stats),
            ),
        )
        self.conn.commit()

    # ------------------------------------------------------------------ queries
    def query_player_records(self, player_id=None, generation=None, realisation_id=None):
        clauses, params = [], []
        if player_id is not None:
            clauses.append("player_id = ?"); params.append(player_id)
        if generation is not None:
            clauses.append("generation = ?"); params.append(generation)
        if realisation_id is not None:
            clauses.append("realisation_id = ?"); params.append(realisation_id)
        sql = "SELECT * FROM player_records"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        return [self._row_to_player_record(r) for r in self.conn.execute(sql, params)]

    def query_realisation_logs(self, generation=None, realisation_id=None):
        clauses, params = [], []
        if generation is not None:
            clauses.append("generation = ?"); params.append(generation)
        if realisation_id is not None:
            clauses.append("realisation_id = ?"); params.append(realisation_id)
        sql = "SELECT * FROM realisation_logs"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        return [self._row_to_realisation_log(r) for r in self.conn.execute(sql, params)]

    def all_player_records(self):
        return self.query_player_records()

    def all_realisation_logs(self):
        return self.query_realisation_logs()

    # ------------------------------------------------------------------ mapping
    @staticmethod
    def _row_to_player_record(row: sqlite3.Row) -> PlayerRecord:
        return PlayerRecord(
            player_id=row["player_id"],
            generation=row["generation"],
            realisation_id=row["realisation_id"],
            action=_encoding.loads(row["action"]),
            raw_payoff=row["raw_payoff"],
            utility=row["utility"],
            agent_ids=_encoding.loads(row["agent_ids"]),
            context=_encoding.loads(row["context"]),
        )

    @staticmethod
    def _row_to_realisation_log(row: sqlite3.Row) -> RealisationLog:
        return RealisationLog(
            realisation_id=row["realisation_id"],
            generation=row["generation"],
            generation_seed=row["generation_seed"],
            dynamics_seed=row["dynamics_seed"],
            agent_ids=_encoding.loads(row["agent_ids"]),
            environment_stats=_encoding.loads(row["environment_stats"]),
        )

    def close(self) -> None:
        self.conn.close()
