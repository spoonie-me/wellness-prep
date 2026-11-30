"""Try Wellness Prep without Portable Computer: starts server.py and plays the model's part on visit-a.
The line picks are typed in this script, so this shows the code, not what a model would choose."""
import json
import subprocess
import sys
from pathlib import Path

PICKS = {"hra": [4], "history": [6, 7], "providers": [8], "measurements": [5], "schedule": [9, 10],
         "substance": [11], "opioids": [12]}
findings = [{"element": k, "sources": [f"visit-a.txt:{n}" for n in v]} for k, v in PICKS.items()]
call = {"name": "submit_prep", "arguments": {"chart": "visit-a.txt", "findings": findings}}
messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": call}]
server = Path(__file__).resolve().parent.parent / "server.py"
done = subprocess.run([sys.executable, str(server)], input="".join(json.dumps(m) + "\n" for m in messages),
                      capture_output=True, text=True, timeout=60)
reply = json.loads(done.stdout.splitlines()[-1])["result"]
if reply["isError"]:
    sys.exit(reply["content"][0]["text"])
print(reply["content"][0]["text"])
