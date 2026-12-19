# Tests

The tests are split by what they can prove.

## Host-only

`tests/unit/` runs without a phone and `tests/unit/test_gates.py`,
`test_state.py` and `test_launcher.py` check the launcher gate rules and state
file. `pc-trigger/tests/test_t8030.c` checks the payload math and the two T8030
bootstrap array sizes. It does **not** prove that any iPhone boots.

```sh
make test-python
make -C pc-trigger test
```

`make test-module` compiles the xHCI kernel module on Wimbledon and proves it
builds against the running kernel headers. It does not load or test the module.

## Physical iPhone

`tests/hardware/README.md` lists the observations that only the physical iPhone SE
2020 can provide. The launcher stores each result in `state/results.json`. No
result is inferred from CI, a host scan or a `lsusb` listing of a device in iOS
mode.

The destructive internal install stays gated until the pwned-DFU, RAM touch,
RAM Wi-Fi, RAM storage and disk-file desktop gates are recorded as passed.
