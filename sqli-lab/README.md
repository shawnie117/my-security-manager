# SQL Injection Lab (learning only)

A small, deliberately vulnerable search endpoint. It mirrors the search in My Security Manager, but builds the SQL by string concatenation.

**Scope:** `127.0.0.1:8200` only. Do not point these payloads at any other system.

## Files
- `vulnerable_app.py`: the vulnerable server (Python standard library only, no install needed).
- `sqli_poc.py`: the proof of concept. It sends five payloads and prints what the server does.
- `lab.db`: created automatically when the server starts.

## Run it

Terminal 1:
```powershell
cd c:\work\cursor-projects\pentest-learning\sqli-lab
python vulnerable_app.py
```

Terminal 2:
```powershell
cd c:\work\cursor-projects\pentest-learning\sqli-lab
python sqli_poc.py
```

## What the POC shows

| # | Payload | Technique | What you see |
|---|---|---|---|
| 1 | `Bank` | Baseline | One row: alice's Bank entry |
| 2 | `'` | Error-based detection | SQL syntax error in the response |
| 3 | `x' OR 1=1 --` | Boolean injection | Bob's entries appear, which alice should not see |
| 4 | `zzz' UNION SELECT 1, name, sql FROM sqlite_master --` | UNION-based | Table definitions leak |
| 5 | `zzz' UNION SELECT id, username, password_hash FROM users --` | UNION-based | Password hashes leak |

## Why it works (the bug)

The vulnerable line in `vulnerable_app.py`:
```python
sql = "SELECT ... WHERE user_id = 1 AND site_name LIKE '%" + q + "%'"
```

The user's input becomes part of the SQL command, so input containing a quote can end the string and add its own commands. Here `--` comments out the rest of the query.

## Try it yourself (no script)

Open this in a browser or use Burp Repeater:
```
http://127.0.0.1:8200/search?q=x'%20OR%201=1%20--
```

Then try the same payloads from the table. Notice how the `query` field in the response shows the exact SQL that ran.

## Next step (not done yet)

After you've reproduced all five payloads, we'll write the fix. It's a one-line change: pass the input as a parameter (`?`) instead of concatenating it. Then you rerun the POC and see every payload fail.
