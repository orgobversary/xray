# Security and report handling

For sensitive issues, use GitHub private vulnerability reporting when available. If the option is unavailable, open an issue requesting a private contact channel. Include the XRAY version and a minimal synthetic example when reporting privately.

Local inspection reads source and manifests. Remote inspection also invokes Git from the operator's PATH and inherits local Git configuration, credential helpers, environment, and network access. Use an environment whose Git settings and helpers you trust. The clone is shallow, prompts are disabled, and archive materialization filters links and traversal paths.

The default inventory covers up to 5,000 files, with 256 KiB per file and 32 MiB of scanned content. Git transfer size and temporary clone disk use can exceed these amounts. For the local-first 0.1.0 release, use an existing local checkout when bandwidth or disk budgets are strict.

After cloning, XRAY gives the entire Git archive operation 30 seconds, including time spent waiting for a header, reading a file, and waiting for Git to exit. On timeout the CLI reports an error, reaps the archive process, and removes its temporary checkout and extracted files.

Before sharing JSON, review the source path or URL, filenames, imports, symbols, command strings, dependency declarations, warnings, and RPM scriptlet text. Create a separate redacted copy or reproduce the finding with a synthetic fixture. Common credential filename exclusions cover only some sensitive data. Terminal escaping protects display and leaves identifying information visible.
