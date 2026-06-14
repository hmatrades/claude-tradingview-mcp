-- Return the front TradingView window's region as "x,y,w,h". READ-ONLY: only reads
-- `position` and `size`. The Python layer hands these to macOS `screencapture -R`
-- so ONLY the TradingView window is captured — never the full screen, never other apps.
tell application "System Events"
	if not (exists process "__APP_NAME__") then return "ERR:NOT_RUNNING"
	tell process "__APP_NAME__"
		try
			if (count of windows) is 0 then return "ERR:NO_WINDOW"
			set pos to position of front window
			set sz to size of front window
			return ((item 1 of pos) as string) & "," & ((item 2 of pos) as string) & "," & ((item 1 of sz) as string) & "," & ((item 2 of sz) as string)
		on error errMsg number errNum
			return "ERR:" & errNum & ":" & errMsg
		end try
	end tell
end tell
