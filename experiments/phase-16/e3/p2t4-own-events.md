# Events of task P2-T4 (experiment-engineer), recorded by the agent that had them

Cited by the Phase 16 rows of the E3 ledgers.
These are self-reports; no other record of them existed at the cutoff.

- OWN-1: guard-dangerous blocked a read-only awk and sed command over STATUS.md; the scan did not finish within 6 seconds.
  The command was not rerun; the lines were read with the Read tool.
- OWN-2: guard-dangerous blocked a read-only search that named the Phase 15 gate file, as a shell write to it.
  The search was not repeated with that file; narrower commands that left it out were run.
- OWN-3: the Phase 15 gate file and run log were read with shell cat, not with the Read tool (reads only).
- OWN-4: experiments/phase-16/e3_tables.py was edited by a one-time Python patch script in the scratchpad, not with the Edit tool.
- OWN-5: the patch script failed once on an end marker, and the first run of the extended E3 script failed with 4 errors (2 CSV rows with unquoted commas, 2 anchors not found); neither failed run wrote any output.
