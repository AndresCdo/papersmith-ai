## Target layout

```
<repo>/
├── <Name>/                    Notebooks/  Data/ (only if data exists)  Results/  Models/
├── src/<Package>/             the implementation (.py), one module per mathematical object
├── src/<Package>_Benchmark/   the harness: configuration, material, wiring, verdict
├── tests/                     smoke, invariants, synthetic, findings + audit + remedies
├── tools/ (only if needed)    launches and operates runs; implements no equation
└── pyproject.toml             isolation marker: anchors pytest/ruff to this repo
```

`<Name>` is chosen by the user. `<Package>` is its importable form: a hyphen is
legal in a directory but not in a Python identifier, so `Example-Method/` pairs with
`src/Example_Method/`. Never scaffold `src/<Name>/` when the two differ — nothing
could import it. Pre-existing code moves to its own package under `src/`, never
into `src/<Package>/`. `pyproject.toml` must carry
`[tool.pytest.ini_options]` with `pythonpath = ["src"]`: without it the suite
cannot import the package offline, and an existing file that lacks the table
counts as a gap, not as compliance.

**The benchmark is a sibling package, never a subfolder of the method's.** Two rules
already in force decide this between them, and there is exactly one place left that
satisfies both: `verify` recurses into `src/<Package>/` demanding `__provenance__`
from every module, and it counts any tracked `.py` outside `src/` and `tests/` as a
stray module. So a harness beside the notebooks breaks the structure at the first
commit, and a harness inside the method's package breaks the fidelity — unless
somebody stamps a provenance on it, which is worse than either: provenance says
"this module implements these equations", a harness implements none, and falsifying
it hollows out the one check that keeps the code tied to the mathematics.

Nothing in the benchmark package is part of the formulation. Deleting it leaves the
method intact, which is the property the name is promising.

**And `tools/` exists for the same reason, reached the same way.** A script that
wires this repository into a run — declaring which backend it hands work to,
and at what capacity — has nowhere else to go. Not the method's package: it
implements no equation, so it could only sit there by declaring a
`__provenance__` it has no right to, and that is the falsified stamp the
paragraph above refuses. Not the benchmark's package: that one trains and
measures, and declaring a backend is neither. And not untracked, because then
the configuration of a run that costs hours lives on one disk and no later
session can reproduce how it was launched. No place existed for that
declaration, and that absence is the argument for naming one. The launching
machinery itself — the part identical for every repository — has since moved
to the forge's `remote-execution` skill; the revocation note further below
records what moved and why.

**What puts anything there is a command, not a template.** `remote_cli generate-job`
writes a job folder at `tools/<service>/<job-name>/` — a `run-config.json` pinning
the commit, the clone paths and the entry point, beside the runner the service
executes. That is the exact shape the admission guard accepts, so nothing here
scaffolds a `tools/` template and nothing here invents a second one: the directory
exists because a generated job needs somewhere to live, and the generator is what
decides its contents.

It is a named place and not an amnesty. A `.py` loose at the top of the repository
is still a stray module. And nothing under `tools/` is ever asked for a
provenance, because the scan only ever recurses into `src/<Package>/` — which is
exactly what stops a launcher from being able to claim it implements anything.
