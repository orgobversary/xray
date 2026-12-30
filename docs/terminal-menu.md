# Entering XRAY through the terminal menu

![XRAY terminal menu with orb artwork and numbered inspection choices](assets/branding/xray-menu.svg)

Run from an XRAY checkout:

```bash
python3 code_xray.py
```

After installation, `code-xray` opens the same menu. The explicit form is
`code-xray menu`. Both stdin and stdout must be interactive terminals. A bare
invocation in a script still reports a missing command, and explicit `menu`
with either stream redirected exits with status 2 before asking for input.

## Choose an operation

| Choice | Operation | Target and options |
| --- | --- | --- |
| `1` | Scan source | Local file, directory, or HTTPS Git clone URL |
| `2` | Inspect engineering declarations | Local directory |
| `3` | Map a project | Local directory; choose groups, folders, or Python imports |
| `4` | Query an RPM | Choose an RPM file or an installed package name |
| `H` | Read CLI help | Prints the existing top-level command help |
| `V` | Read the version | Prints XRAY's current software version |
| `Q` | Quit | Returns status 0 |

The menu does not inspect the current directory on entry. For Scan, Inspect,
and Map, pressing Enter at the target prompt selects `.`. RPM requires a
nonempty target. Enter `:back` at a target or option prompt to return without
starting an inspection. Quit, help, and version are case-insensitive.

Paths containing spaces need no shell quotes at the prompt. The entire answer
is passed as one literal target, after argparse's `--` separator. Shell
substitutions and command strings are not evaluated. Control characters in
targets are rejected. Existing source limits, exclusions, URL validation,
temporary-directory cleanup, and RPM query behavior remain in the scanner.

After a report, press Enter to return to the menu. Reports remain in the
terminal scrollback; the menu does not clear the terminal or animate a fake
workflow. An inspection error is displayed before returning. EOF exits the
menu cleanly; Ctrl-C returns status 130.

## Color, size, and character support

```bash
code-xray menu --color auto
code-xray menu --color always
code-xray menu --color never
```

The existing XRAY color policy applies: `auto` checks the terminal, `TERM`, and
the presence of `NO_COLOR`; `always` explicitly forces color, and `never`
disables it. Colors use XRAY's existing standard ANSI palette. Plain mode
retains the layout and artwork.

The full orb card uses 60 columns and fits a terminal at least 24 rows high.
Smaller heights use a compact card. Widths below 60 use wrapped, unboxed text.
If stdout's encoding cannot represent the frame characters, the frame uses
ASCII. The display uses line input and number choices rather than curses or
raw-terminal mode. No runtime dependencies or external Bash scripts are added.

## Direct commands and reports

Existing direct commands bypass the menu, even when used from a terminal:

```bash
code-xray map . --view imports
code-xray scan . --json > report.json
code-xray inspect . --json -o engineering.json
code-xray --help
code-xray --version
```

The menu offers ordinary human-readable reports using the existing command
defaults. Use direct commands for JSON, saved output, section selection, row
limits, additional exclusions, or other advanced flags. Menus and banners are
not inserted into those outputs. Existing output-overwrite protection applies.

## Artwork source

The orb is adapted from `02-xray-orb.sh` in the owner's Bruce Banner collection:

- Repository: `orgobversary/brucebanner` (private source collection).
- Revision: `839526fea8c088c872a86cc2fc5f8a6021896de1`.
- Source path:
  `docs/obversary-visuals-starter/obversary-visuals/generators/heredocs/02-xray-orb.sh`.
- The terminal-card treatment follows the same collection's
  `09-terminal-card.sh` recipe.
- MIT license, copyright 2026 bmo; the notice is retained in XRAY's LICENSE.

The trusted artwork is embedded in `code_xray.py`, so standalone scripts,
installed wheels, and wheels rebuilt from the source archive have the same
menu. There is no runtime dependency on access to the private source collection.
Inspected content continues through XRAY's existing terminal-control sanitizer.
