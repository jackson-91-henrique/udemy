from app import audio_processing


def test_concat_joins_parts_in_order(tmp_path):
    first, second = tmp_path / "a.mp3", tmp_path / "b.mp3"
    first.write_bytes(b"AAA")
    second.write_bytes(b"BBB")
    output = audio_processing.concat_mp3([first, second], tmp_path / "saida" / "final.mp3")
    assert output.read_bytes() == b"AAABBB"


def test_without_adjustments_the_file_is_copied(tmp_path):
    source, destination = tmp_path / "src.mp3", tmp_path / "dst.mp3"
    source.write_bytes(b"123")
    audio_processing.apply_speed_and_volume(source, destination, speed=1.0, volume_factor=1.0)
    assert destination.read_bytes() == b"123"


def test_find_ffmpeg_prefers_configured_file(tmp_path):
    exe = tmp_path / "ffmpeg.exe"
    exe.write_bytes(b"x")
    assert audio_processing.find_ffmpeg(str(exe)) == str(exe)


def test_find_ffmpeg_uses_winget_alias_when_path_is_stale(tmp_path, monkeypatch):
    links = tmp_path / "Microsoft" / "WinGet" / "Links"
    links.mkdir(parents=True)
    alias = links / "ffmpeg.exe"
    alias.write_bytes(b"x")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(audio_processing.shutil, "which", lambda name: None)
    assert audio_processing.find_ffmpeg("ffmpeg") == str(alias)


def test_find_ffmpeg_searches_winget_packages(tmp_path, monkeypatch):
    bin_dir = (tmp_path / "Microsoft" / "WinGet" / "Packages"
               / "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
               / "ffmpeg-9.1-full_build" / "bin")
    bin_dir.mkdir(parents=True)
    exe = bin_dir / "ffmpeg.exe"
    exe.write_bytes(b"x")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(audio_processing.shutil, "which", lambda name: None)
    assert audio_processing.find_ffmpeg("ffmpeg") == str(exe)


def test_find_ffmpeg_returns_none_when_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(audio_processing.shutil, "which", lambda name: None)
    assert audio_processing.find_ffmpeg("ffmpeg") is None
