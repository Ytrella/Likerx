"""Offline contract only. No HTTP receiver/client, credentials, cookies, or browser.
All grants and receipts are laboratory fixtures supplied by an already trusted
adapter. This module cannot authenticate anyone or verify a webhook signature.
"""
import json
import sqlite3


def int64_id(x):
    if type(x) is not int or not 0 < x <= 2**63 - 1:
        raise ValueError("request_id")
    return str(x)  # no conversion through a JS double


def ready_from_verified_body(body):
    """Input must already be verified by the service's production webhook layer.
    Real binding/validation of raw body, app key & timestamp is out of scope."""
    if body.get("event") != "portability.download.ready" or not isinstance(body.get("client_key"), str):
        raise ValueError("event")
    return (body["client_key"], int64_id(json.loads(body["content"])["request_id"]), body.get("user_openid"))


class Gates:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS grant_meta(
             app TEXT,subject TEXT,epoch INTEGER,eligible INTEGER,until INTEGER,
             PRIMARY KEY(app,subject));
          CREATE TABLE IF NOT EXISTS local_intent(
             id TEXT PRIMARY KEY, app TEXT, subject TEXT, epoch INTEGER,
             remote TEXT, stage TEXT,
             UNIQUE(app,remote));
          CREATE TABLE IF NOT EXISTS early_ready(
             app TEXT, remote TEXT, subject TEXT, seen INTEGER, PRIMARY KEY(app,remote));
        """)

    def fixture_grant(self, app, sub, *, region="eligible", approved=True, sandbox=False,
                      scoped=True, until=1000):
        # Region is a test enum representing affirmative provider eligibility;
        # never infer it from IP/language/phone/locale in an actual app.
        ok = approved and not sandbox and region == "eligible" and scoped
        with self.db:
            self.db.execute("""INSERT INTO grant_meta VALUES(?,?,1,?,?)
                ON CONFLICT(app,subject) DO UPDATE SET epoch=epoch+1,eligible=excluded.eligible,
                until=excluded.until""", (app, sub, int(ok), until))

    def _ok(self, app, sub, epoch, now):
        row = self.db.execute("SELECT epoch,eligible,until FROM grant_meta WHERE app=? AND subject=?",
                              (app, sub)).fetchone()
        return bool(row and row[0] == epoch and row[1] and now < row[2])

    def begin(self, key, app, sub, now):
        row = self.db.execute("SELECT epoch FROM grant_meta WHERE app=? AND subject=?", (app, sub)).fetchone()
        if not row or not self._ok(app, sub, row[0], now):
            return "NO_SOURCE"
        with self.db:
            self.db.execute("INSERT INTO local_intent VALUES(?,?,?,?,NULL,'UNKNOWN_CREATE')",
                            (key, app, sub, row[0]))
        return "LOCAL_INTENT"  # no remote POST here

    def bind_authoritative_receipt(self, key, remote, now):
        """Only an authenticated matching response to this exact create call, never a webhook."""
        rid = int64_id(remote)
        with self.db:
            row = self.db.execute("SELECT app,subject,epoch,stage FROM local_intent WHERE id=?", (key,)).fetchone()
            if not row or row[3] != "UNKNOWN_CREATE" or not self._ok(*row[:3], now):
                return "DROP"
            app, sub, ep = row[:3]
            early = self.db.execute("SELECT subject,seen FROM early_ready WHERE app=? AND remote=?",
                                    (app, rid)).fetchone()
            matched = bool(early and (early[0] is None or early[0] == sub) and 0 <= now - early[1] <= 900)
            self.db.execute("UPDATE local_intent SET remote=?,stage=? WHERE id=?",
                            (rid, "CHECK_QUEUED" if matched else "BOUND", key))
            self.db.execute("DELETE FROM early_ready WHERE app=? AND remote=?", (app, rid))
            return "CHECK_QUEUED" if matched else "BOUND"

    def ready(self, app, rid, claimed_subject, now):
        # rid comes only from ready_from_verified_body; no raw body persisted.
        with self.db:
            self.db.execute("DELETE FROM early_ready WHERE seen < ?", (now-900,))
            row = self.db.execute("SELECT id,subject,epoch,stage FROM local_intent WHERE app=? AND remote=?",
                                  (app, rid)).fetchone()
            if row:
                key, sub, ep, stage = row
                if (claimed_subject is not None and claimed_subject != sub) or not self._ok(app, sub, ep, now):
                    return "DROP"
                if stage == "CHECK_QUEUED": return "DUPLICATE"
                if stage != "BOUND": return "DROP"
                self.db.execute("UPDATE local_intent SET stage='CHECK_QUEUED' WHERE id=?", (key,))
                return "CHECK_QUEUED"  # not "download" or "imported"
            # Store only when a live but unbound create exists; no selection by nearest time,
            # no iteration through grants, no network probe. Bounded transient holding area.
            any_live = self.db.execute("""SELECT 1 FROM local_intent i JOIN grant_meta g
                ON i.app=g.app AND i.subject=g.subject AND i.epoch=g.epoch
                WHERE i.app=? AND i.stage='UNKNOWN_CREATE' AND g.eligible=1 AND g.until>?
                AND (? IS NULL OR i.subject=?) LIMIT 1""", (app, now, claimed_subject, claimed_subject)).fetchone()
            if not any_live: return "DROP"
            n = self.db.execute("SELECT COUNT(*) FROM early_ready WHERE app=?", (app,)).fetchone()[0]
            if n >= 32: return "DROP_CAP"
            self.db.execute("INSERT OR IGNORE INTO early_ready VALUES(?,?,?,?)", (app,rid,claimed_subject,now))
            return "QUARANTINE"

    def pending_checks(self, now):
        return self.db.execute("""SELECT i.id,i.remote FROM local_intent i JOIN grant_meta g
           ON i.app=g.app AND i.subject=g.subject AND i.epoch=g.epoch WHERE
           i.stage='CHECK_QUEUED' AND g.eligible=1 AND g.until>? ORDER BY i.id""", (now,)).fetchall()

    def disconnect(self, app, sub):
        with self.db:
            self.db.execute("UPDATE grant_meta SET epoch=epoch+1,eligible=0 WHERE app=? AND subject=?",
                            (app,sub))
            self.db.execute("DELETE FROM local_intent WHERE app=? AND subject=?", (app,sub))
            # Unattributed quarantined signals can safely be dropped on revoke, not reassigned.
            self.db.execute("DELETE FROM early_ready WHERE app=? AND (subject=? OR subject IS NULL)", (app,sub))
