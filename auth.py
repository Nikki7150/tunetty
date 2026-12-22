import subprocess

def get_now_playing() -> dict | None:
    script = '''
    if application "Spotify" is running then
        tell application "Spotify"
            set state to player state as string
            if state is "stopped" then
                return "stopped"
            else
                set trackTitle to name of current track
                set trackArtist to artist of current track
                set trackAlbum to album of current track
                set trackArtUrl to artwork url of current track
                set trackDuration to duration of current track
                set trackPosition to player position
                return state & " ||| " & trackTitle & " ||| " & trackArtist & " ||| " & trackAlbum & " ||| " & trackArtUrl & " ||| " & trackDuration & " ||| " & trackPosition
            end if
        end tell
    else
        return "not_running"
    end if
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Apple Script failed (code {result.returncode}): {result.stderr.strip()}")
        return None
    output = result.stdout.strip()
    if output in ("not_running", "stopped"):
        return { "state": output }
    parts = output.split(" ||| ")
    if len(parts) != 7:
        print(f"Unexpected output format: {output}")
        return None
    state, title, artist, album, art_url, duration, position = parts
    return {
        "state": state,
        "title": title,
        "artist": artist,
        "album": album,
        "art_url": art_url,
        "duration_ms": int(float(duration)),
        "position_ms": int(float(position) * 1000)
    }

print(get_now_playing())