# Inspect Robinshood

From the XRAY checkout, clone [Robinshood](https://github.com/orgobversary/robinshood) alongside XRAY.

```bash
git clone https://github.com/orgobversary/robinshood.git ../robinshood
python3 code_xray.py inspect ../robinshood
python3 code_xray.py map ../robinshood --view imports
```

Compare the engineering findings with [Robinshood’s pyproject.toml](https://github.com/orgobversary/robinshood/blob/main/pyproject.toml). The import map points to the source files and line numbers for each declaration.
