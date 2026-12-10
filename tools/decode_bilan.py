"""Decode the data line of a Setlist or Kick-off report (email body pasted on stdin or as a file).
Usage: python3 tools/decode_bilan.py bilan.txt   ->  prints the JSON."""
import sys, re, base64, gzip, json
txt = open(sys.argv[1], encoding='utf-8').read() if len(sys.argv) > 1 else sys.stdin.read()
m = re.search(r'(?:SETLIST|KICKOFF)-DATA v1\s+([GJ]):([A-Za-z0-9+/=\s]+)', txt)
if not m:
    sys.exit('No SETLIST-DATA or KICKOFF-DATA code found')
raw = base64.b64decode(re.sub(r'\s+', '', m.group(2)))
data = json.loads(gzip.decompress(raw) if m.group(1) == 'G' else raw)
print(json.dumps(data, ensure_ascii=False, indent=1))
