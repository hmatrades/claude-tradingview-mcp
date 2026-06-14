-- Read the front TradingView window title. READ-ONLY: only `name of front window`.
-- The __APP_NAME__ token is replaced by the configured process name at runtime.
tell application "System Events"
	if not (exists process "__APP_NAME__") then return "ERR:NOT_RUNNING"
	tell process "__APP_NAME__"
		try
			if (count of windows) is 0 then return "ERR:NO_WINDOW"
			return name of front window
		on error errMsg number errNum
			return "ERR:" & errNum & ":" & errMsg
		end try
	end tell
end tell
