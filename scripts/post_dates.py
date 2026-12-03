"""Keep article dates with the Markdown body they describe."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile

STATE = Path("src/post-dates.json")


class PostDates:
    def __init__(self):
        self.saved = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
        self.current = {}
        # Undoing an unpublished edit can restore the committed body's date.
        self.committed = {}
        if Path(".git").exists():
            result = subprocess.run(["git", "show", f"HEAD:{STATE.as_posix()}"],
                                    capture_output=True, check=False)
            if result.returncode == 0:
                self.committed = json.loads(result.stdout)

    def resolve(self, key, body, source_path, published, initial_date):
        digest = sha256(body.encode("utf-8")).hexdigest()
        records = [record for state in (self.saved, self.committed)
                   if (record := state.get(key)) is not None]
        for record in records:
            if record["sha256"] == digest:
                updated = record["updated"]
                break
        else:
            updated = initial_date
            if records:
                edited = date.fromtimestamp(source_path.stat().st_mtime).isoformat()
                updated = max(edited, records[0]["updated"], initial_date)

        updated = max(updated, published)
        self.current[key] = {"sha256": digest, "updated": updated}
        return updated

    def save(self):
        if self.current == self.saved:
            return
        # Replace the complete index only after a successful site build.
        with NamedTemporaryFile("w", encoding="utf-8", dir=STATE.parent,
                                delete=False) as out:
            json.dump(self.current, out, ensure_ascii=False, sort_keys=True, indent=2)
            out.write("\n")
        Path(out.name).replace(STATE)
