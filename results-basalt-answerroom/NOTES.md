# Basalt: test 4 with answer-room at its default

**Date:** December 18, 2026. **Engine:** Basalt v0.7.2 (prebuilt `basalt-v0.7.2-linux-x64`), same binary and same model file as the previous run in `results-basalt/` (`Inkling-2-Mini-NVFP4-MX8.basalt`, SHA-256 `28ec7072…1b99`). **Hardware:** RTX 5060 Laptop GPU, 8 GB of VRAM, 30 GB of RAM (23 GB available before the start).

The only intended change from the previous run is that the `answer-room` line is removed, so the server uses its default. Everything else is as in `REPORT_INKLING_BASALT.md`.

## Configuration

`basalt_config_answerroom.json`:

```json
{
  "version": 2,
  "models": [
    {
      "model": "Inkling-2-Mini-NVFP4-MX8.basalt",
      "max-context": 32768,
      "kv": "int8",
      "max-running": 4,
      "temperature": 1.0,
      "top-p": 1.0,
      "top-k": 0,
      "min-p": 0.0,
      "thinking-loop-tokens": 0
    }
  ],
  "server": { "host": "127.0.0.1", "port": 8080 }
}
```

Started with `bin/basalt serve --config basalt_config_answerroom.json --python <venv>/bin/python`. The `--python` flag points at the virtualenv with Basalt's Python dependencies, as in the previous run. The model file is the same as before.

Startup line from the server log: `Inkling 2 Mini  ctx=32768 kv=int8 max-running=4 spec=16 temp=1.0 top_p=1.0`, identical to the previous run. Placement: `cuda0=1.9GiB ram=15.1GiB`.

**Effective value of answer-room: not visible.** It does not appear in the server's startup log, in the engine log, in `GET /props` or in the process arguments (`--max-context 32768 --kv int8 --max-running 4 --gpu 0 --grammar on`). Basalt's documentation (`docs/configuration/sampling.md`) states that the default is `auto`, with a reserve of `min(max(512, cap // 4), cap // 2)`; this was not confirmed from the running server.

Harness unchanged: `RESULTS_DIR=results-basalt-answerroom/runN python3 harness/run_t4.py high`, `max_tokens` 12,000, 2 requests at a time. The two runs ran one after the other on the same server instance. The previous run was part of `run_all.sh`, on a server instance that had already served test 1–3.

## Run tables

### run1

Total generated tokens: 49,970; wall time: 1042 s.

| Problem | Language | First attempt | Final |
|---|---|---|---|
| leaderboard | python | 9/9 | 9/9 |
| leaderboard | javascript | 9/9 | 9/9 |
| leaderboard | rust | 9/9 | 9/9 |
| leaderboard | bash | 4/9 | 8/9 |
| brackets | python | 8/8 | 8/8 |
| brackets | javascript | 8/8 | 8/8 |
| brackets | rust | 8/8 | 8/8 |
| brackets | bash | 8/8 | 8/8 |

### run2

Total generated tokens: 45,097; wall time: 915 s.

| Problem | Language | First attempt | Final |
|---|---|---|---|
| leaderboard | python | 9/9 | 9/9 |
| leaderboard | javascript | 9/9 | 9/9 |
| leaderboard | rust | 9/9 | 9/9 |
| leaderboard | bash | 2/9 | 9/9 |
| brackets | python | 8/8 | 8/8 |
| brackets | javascript | 8/8 | 8/8 |
| brackets | rust | 8/8 | 8/8 |
| brackets | bash | 8/8 | 8/8 |

### Previous run (`results-basalt/`, answer-room 0)

Total generated tokens: 52,316; wall time: 1118 s.

| Problem | Language | First attempt | Final |
|---|---|---|---|
| leaderboard | python | 9/9 | 9/9 |
| leaderboard | javascript | 9/9 | 9/9 |
| leaderboard | rust | 9/9 | 9/9 |
| leaderboard | bash | 2/9 | 2/9 |
| brackets | python | 8/8 | 8/8 |
| brackets | javascript | 8/8 | 8/8 |
| brackets | rust | 8/8 | 8/8 |
| brackets | bash | 8/8 | 8/8 |

## Bash attempts

| Run | Problem | Attempt | finish_reason | gen_tokens | Reasoning (chars) | Script in the answer | Cases passed | Failure message |
|---|---|---|---|---|---|---|---|---|
| run1 | leaderboard | 1 | stop | 10931 | 28,888 | yes | 4/9 | sent to the model, see below |
| run1 | leaderboard | 2 | stop | 10648 | 24,676 | yes | 8/9 | recorded, not sent (no further attempt) |
| run1 | brackets | 1 | stop | 9764 | 28,504 | yes | 8/8 | — |
| run2 | leaderboard | 1 | stop | 11115 | 29,457 | yes | 2/9 | sent to the model, see below |
| run2 | leaderboard | 2 | stop | 10703 | 26,316 | yes | 9/9 | — |
| run2 | brackets | 1 | stop | 4512 | 11,986 | yes | 8/8 | — |
| previous (answer-room 0) | leaderboard | 1 | length | 12000 | 40,930 | no | 2/9 | sent to the model, see below |
| previous (answer-room 0) | leaderboard | 2 | length | 12000 | 36,795 | no | 2/9 | recorded, not sent (no further attempt) |
| previous (answer-room 0) | brackets | 1 | stop | 4890 | 15,364 | yes | 8/8 | — |

## Failure messages

The harness records the first failing case of each attempt. When another attempt follows, it sends that text back to the model inside: "Your program fails on a test:" … "Fix it and reply with the complete program".

**run1, leaderboard, attempt 1** (sent to the model):

```
Input:
'alice,10\nbob,20\ncarol,15\ndave,5\n'
Expected stdout:
'bob: 20\ncarol: 15\nalice: 10\n'
Got stdout:
'bob: 20\ncarol: 15\ndave: 5\n'
Exit code 0, stderr:

```

**run1, leaderboard, attempt 2** (not sent: no further attempt):

```
Input:
'a,1,2\n,5\nb,\nc,abc\nd,+4\ne,-2\nf,1.5\ng, -9 \n\n'
Expected stdout:
'd: 4\ne: -2\ng: -9\n'
Got stdout:
'd: 4\ne: \ng: \n'
Exit code 0, stderr:
/tmp/tmpdnwmur4c/main.sh: line 32: printf: -%: invalid option
printf: usage: printf [-v var] format [arguments]
/tmp/tmpdnwmur4c/main.sh: line 32: printf: -%: invalid option
printf: usage: printf [-v var] format [arguments]

```

**run2, leaderboard, attempt 1** (sent to the model):

```
Input:
'alice,10\nbob,20\ncarol,15\ndave,5\n'
Expected stdout:
'bob: 20\ncarol: 15\nalice: 10\n'
Got stdout:
''
Exit code 0, stderr:
/tmp/tmpj08itg81/main.sh: line 52: local: can only be used in a function
/tmp/tmpj08itg81/main.sh: line 52: local: can only be used in a function
/tmp/tmpj08itg81/main.sh: line 52: local: can only be used in a function
/tmp/tmpj08itg81/main.sh: line 52: local: can only be used in a function

```

**previous (answer-room 0), leaderboard, attempt 1** (sent to the model):

```
Input:
'alice,10\nbob,20\ncarol,15\ndave,5\n'
Expected stdout:
'bob: 20\ncarol: 15\nalice: 10\n'
Got stdout:
''
Exit code 0, stderr:

```

**previous (answer-room 0), leaderboard, attempt 2** (not sent: no further attempt):

```
Input:
'alice,10\nbob,20\ncarol,15\ndave,5\n'
Expected stdout:
'bob: 20\ncarol: 15\nalice: 10\n'
Got stdout:
''
Exit code 0, stderr:

```

