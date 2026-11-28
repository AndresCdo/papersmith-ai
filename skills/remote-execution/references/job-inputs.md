## Job inputs

### From the workspace registry

**Job environment variables.** `generate-job --env KEY=VALUE` (repeatable)
writes an `env` object into `run-config.json`, and the runner exports it to
whichever block runs, run or smoke, callable or notebook kernel (and so to
`preflight`'s local rehearsal), beneath the forge's own names. It is for a
fact that belongs to the job rather than to the forge: the device a notebook
should use (`--env MVIA_E8_DEVICE=cuda`), the host label its timing rows
carry (`--env MVIA_TIMING_HOST=colab:<owner>`, which `remote-parallelism`
schema 2 reads for a remote row), a thread count. Generation refuses, and
the reader of every job folder refuses again: a `FORGE_*` name (the runner
sets those per submission); a name the runner or the interpreter decides
(`PATH`, `HOME`, `PYTHONPATH`, `PYTHONHOME`, `LD_*`, `DYLD_*`); a name with a
credential segment (`TOKEN`, `SECRET`, `PASSWORD`, `KEY`, `AUTH`, …); a value
that looks like a credential (a known token shape, a private key, a URL with
a password); a name given twice; more than 64 entries, or a value over 4096
characters or holding a NUL or a line break. `run-config.json` is uploaded
and kept beside the job, so a credential never travels this way. The runner
re-checks the structural half (`runner_invoke.job_environment`). Without
`--env`, no block is written and nothing changes.

`generate-job --dataset <slug>` (repeatable; also on `generate-jobs`) resolves
the slug in the workspace's `datasets/registry.json` (`--workspace` overrides
which workspace) through the datasets skill's own `job_input()`. Its ref is
the published remote when that is public, else the public dataset page its
source URL names on a dataset host that recognizes it. The ref is declared as
an input dataset (after any explicit `--input-dataset`), and the official
preparation's sha256 values -- the prepared data file's and `splits.json`'s --
are recorded as `datasetChecks` in `run-config.json`. The runner exports them
as `FORGE_DATASET_CHECKS` (a JSON object keyed by ref), so the target verifies
the data it reads is the data the preparation was made from. Nothing is
uploaded: an unpublished or private dataset refuses `DATASET_NOT_PUBLISHED` /
`DATASET_NOT_PUBLIC` naming `/datasets publish` with the operator's consent,
an unprepared one `DATASET_NOT_PREPARED`, and one served by a host the
service does not attach from (`Adapter.INPUT_DATASETS_HOST`)
`DATASET_HOST_NOT_ATTACHABLE`. Without `--dataset`, nothing changes.

### Declared by ref

A job that reads a public dataset declares it with `generate-job
--input-dataset <owner>/<slug>` (repeatable), recorded as `inputDatasets` in
`run-config.json`. Each ref is exactly `<owner>/<slug>`, each part letters,
digits, `-` or `_`, and appears once; a malformed or repeated ref refuses at
generation, before anything is written, and on every read of
`run-config.json` (`validate_input_datasets()` in `scripts/jobfolder.py`), so
a hand-edited one refuses at `submit` before anything is sent. A job that
declares none is byte-identical to before: no `inputDatasets` key, nothing
added at submit, nothing exported.

A pushed kernel is a non-interactive session: it cannot attach a dataset at
run time (Kaggle refused `kagglehub.dataset_download(...)` inside one with
`New Datasets cannot be attached in non-interactive sessions`), so the
dataset must be named in the push itself.

1. **Optional capability, not a seventh operation.** A backend that attaches
   declared inputs to the push sets `Adapter.INPUT_DATASETS_ROOT` to the
   directory its jobs find them mounted under, read-only; the ABC keeps its
   six abstract operations. `submit` (single send, campaign and rehearsal
   alike) hands that root to the job as `run_config["inputRoot"]` and reports
   `inputs: attached` (the single-send output's `inputs` key, the campaign
   output's top-level `inputs`). A backend that leaves it `None` (Colab)
   reports `inputs: unsupported` and adds nothing.
2. **Kaggle names them in the push.** `adapters/kaggle.py` adds each
   declared ref to the pushed `kernel-metadata.json`'s `dataset_sources`
   (`INPUT_DATASETS_ROOT = "/kaggle/input"`), and `adapters/kaggle_driver.py`
   maps that key through its closed metadata table onto the save-kernel
   request's `dataset_data_sources` (kagglesdk 0.1.37), as it maps
   `kernel_sources` onto `kernel_data_sources`.
3. **The runner says where they are.** Before the callable or notebook
   starts, `discover_input_datasets()` in `assets/runner_invoke.py` searches
   `inputRoot` (at most four levels down, never inside a match) for a
   directory named after each ref's slug, preferring one whose parent is
   named after its owner -- the sub-path below the root is the service's and
   is never hard-coded, since the carried kernel output appeared under a
   `notebooks/<owner>/<slug>/` segment nobody predicted. It exports
   `FORGE_INPUT_DATASETS`: a JSON object mapping every declared ref to the
   directory found, or to `null` when the backend attached nothing or no
   directory was found. Each ref is one `[inputs]` line in the run log; it
   is never fatal. The target reads the mounted directory when there is
   one and falls back to downloading the dataset only when the value is
   `null`.
