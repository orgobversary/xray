Output docs/assets/demos/robinshood.gif
Set Shell "bash"
Set Width 1200
Set Height 1050
Set FontSize 22
Set FontFamily "Liberation Mono"
Set LetterSpacing 0
Set Padding 20
Set Framerate 8
Set TypingSpeed 12ms
Set CursorBlink false
Set Theme { "name": "XRAY", "black": "#05050D", "red": "#FF6B81", "green": "#91E6B3", "yellow": "#F4C778", "blue": "#8BE9FD", "magenta": "#A78BFA", "cyan": "#8BE9FD", "white": "#E2E8F0", "brightBlack": "#65738B", "brightRed": "#FF91A4", "brightGreen": "#AAEFC4", "brightYellow": "#FFDEA0", "brightBlue": "#A7F2FF", "brightMagenta": "#C5AAFF", "brightCyan": "#B6F4FF", "brightWhite": "#FFFFFF", "background": "#05050D", "foreground": "#E2E8F0", "cursor": "#8BE9FD" }
Hide
Type `export PS1='\[\033[0;35m\]xray\[\033[1;36m\] $\[\033[0m\] '; cd "$XRAY_WALKTHROUGH_DIR"; clear`
Enter
Sleep 500ms
Show
Type "git clone -q https://github.com/orgobversary/xray.git"
Enter
Sleep 5s
Type "cd xray"
Enter
Sleep 500ms
Type "git clone -q https://github.com/orgobversary/robinshood.git ../robinshood"
Enter
Sleep 5s
Ctrl+L
Sleep 500ms
Type "python3 code_xray.py map ../robinshood --limit 1"
Enter
Sleep 15s
Ctrl+L
Sleep 500ms
Type "python3 code_xray.py scan https://github.com/orgobversary/robinshood.git --section entries | fold -s -w 88"
Enter
Sleep 15s
Ctrl+L
Sleep 500ms
Type "python3 code_xray.py rpm ../hello.rpm --limit 2 | fold -s -w 88"
Enter
Sleep 16s
