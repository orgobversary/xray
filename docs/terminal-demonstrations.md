# Inspect Robinshood

From the XRAY checkout, clone [Robinshood](https://github.com/orgobversary/robinshood) alongside XRAY.

```bash
git clone https://github.com/orgobversary/robinshood.git ../robinshood
python3 code_xray.py map ../robinshood
python3 code_xray.py inspect ../robinshood
python3 code_xray.py map ../robinshood --view imports
```

Compare the engineering findings with [Robinshood’s pyproject.toml](https://github.com/orgobversary/robinshood/blob/main/pyproject.toml). The import map points to the source files and line numbers for each declaration.

The [README walkthrough](../README.md#demo) also scans the remote repository and queries a Fedora RPM. See the [inspection guide](inspection-guide.md) for output limits and the distinction between local and remote inspection.
