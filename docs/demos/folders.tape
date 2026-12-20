Output docs/assets/demos/folders.gif
Set Shell "bash"
Set Width 720
Set Height 860
Set FontSize 26
Set FontFamily "Liberation Mono"
Set LetterSpacing 0
Set Padding 18
Set Framerate 12
Set TypingSpeed 35ms
Set CursorBlink false
Set Theme { "name": "XRAY", "black": "#05050D", "red": "#FF6B81", "green": "#91E6B3", "yellow": "#F4C778", "blue": "#8BE9FD", "magenta": "#A78BFA", "cyan": "#8BE9FD", "white": "#E2E8F0", "brightBlack": "#65738B", "brightRed": "#FF91A4", "brightGreen": "#AAEFC4", "brightYellow": "#FFDEA0", "brightBlue": "#A7F2FF", "brightMagenta": "#C5AAFF", "brightCyan": "#B6F4FF", "brightWhite": "#FFFFFF", "background": "#05050D", "foreground": "#E2E8F0", "cursor": "#8BE9FD" }
Hide
Type `export PS1='\[\033[0;35m\]xray\[\033[1;36m\] $\[\033[0m\] '; cd "$XRAY_VHS_ROOT"; xray() { python3 "$XRAY_VHS_CLI" "$@" | sed "s|$XRAY_VHS_ROOT/demo|<demo>|g" | fold -s -w 42; }; clear`
Enter
Sleep 1s
Show
Type "xray map demo --view folders"
Enter
Sleep 7s
