-- Best-effort READ of visible alert text in the TradingView window. READ-ONLY:
-- it only reads the values of static-text UI elements; it never presses a button,
-- never opens the alert dialog, and has no path to create/modify/delete an alert.
-- Returns a newline-joined dump of static texts (the Python layer filters it), or a
-- sentinel on failure. Reading the alerts side-panel is inherently fragile across
-- TradingView versions, so callers treat an empty result as "couldn't read", never
-- as "no alerts exist".
tell application "System Events"
	if not (exists process "__APP_NAME__") then return "ERR:NOT_RUNNING"
	tell process "__APP_NAME__"
		try
			if (count of windows) is 0 then return "ERR:NO_WINDOW"
			set out to ""
			set texts to value of (every static text of front window whose value is not missing value)
			repeat with t in texts
				set out to out & (t as string) & linefeed
			end repeat
			return out
		on error errMsg number errNum
			return "ERR:" & errNum & ":" & errMsg
		end try
	end tell
end tell
