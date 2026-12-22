Output docs/assets/demos/robinshood.gif
Set Shell "bash"
Set Width 1360
Set Height 690
Set FontSize 21
Set FontFamily "JetBrains Mono"
Set LetterSpacing 0
Set Padding 18
Set Framerate 12
Set TypingSpeed 24ms
Set CursorBlink false
Set Theme { "name": "XRAY", "black": "#05050D", "red": "#FF6B81", "green": "#91E6B3", "yellow": "#F4C778", "blue": "#8BE9FD", "magenta": "#A78BFA", "cyan": "#8BE9FD", "white": "#E2E8F0", "brightBlack": "#65738B", "brightRed": "#FF91A4", "brightGreen": "#AAEFC4", "brightYellow": "#FFDEA0", "brightBlue": "#A7F2FF", "brightMagenta": "#C5AAFF", "brightCyan": "#B6F4FF", "brightWhite": "#FFFFFF", "background": "#05050D", "foreground": "#E2E8F0", "cursor": "#8BE9FD" }
Hide
Type `export PS1='\[\033[0;35m\]xray\[\033[1;36m\] $\[\033[0m\] '; clear`
Enter
Sleep 500ms
Show
Type "python3 code_xray.py scan https://github.com/orgobversary/robinshood.git --section entries"
Enter
Sleep 7s
