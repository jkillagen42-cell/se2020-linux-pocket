# Tests

The tests are split by what they can prove.

## Host-only

`tests/unit/` runs without a phone: 57 tests on 2026-12-21 cover the launcher
gate rules and state file, diagnostics and simulated USB devices
(`test_diag.py`), OS options (`test_options.py`), capability split
(`test_capabilities.py`), qualification reports (`test_qualify.py`), the DFU
guide and the launcher parser. `pc-trigger/tests/test_t8030.c` checks payload
math, payload sizes and that every exploit write fits its fixed buffer. It does
**not** prove that any iPhone boots.

```sh
make test-python
make -C pc-trigger test-payload
python3 launcher/diag.py --self-test     # 20 simulated USB/device scenarios
```

`make module-check` (or `bash scripts/kernel-build-env.sh --build`) compiles
the xHCI kernel module against isolated pinned 7.0.0-38 headers with `W=1` and
zero warnings. `make test-module` compiles against the running headers on
Wimblton. Neither loads or tests the module.

## Physical iPhone

`tests/hardware/README.md` lists the observations that only the physical iPhone SE
2020 can provide. The launcher stores each result in `state/results.json`. No
result is inferred from CI, a host scan or a `lsusb` listing of a device in iOS
mode.

The destructive internal install stays gated until the pwned-DFU, RAM touch,
RAM Wi-Fi, RAM storage and disk-file desktop gates are recorded as passed.
