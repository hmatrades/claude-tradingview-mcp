-- Read symbols TradingView currently exposes. READ-ONLY: only `name of every window`.
-- This enumerates open chart windows (a reliable, permission-light proxy for the
-- watchlist). Reading the watchlist side-panel rows is version-fragile UI scripting,
-- so we intentionally use the window list — and never click, type, or modify anything.
tell application "System Events"
	if not (exists process "__APP_NAME__") then return "ERR:NOT_RUNNING"
	tell process "__APP_NAME__"
		try
			return name of every window
		on error errMsg number errNum
			return "ERR:" & errNum & ":" & errMsg
		end try
	end tell
end tell
