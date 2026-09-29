from coldvine.soil import read_tran_metadata, read_tran_tg

FILE = ("Time\tDepth_0.2\tDepth_0.4\tFlag_0.2\tFlag_0.4\r\n"
        "01-Jan-1960\t-7.9\t-7.4\t2\t2\r\n"
        "02-Jan-1960\t-6.8\t\t1\t\r\n"
        "03-Jan-1960\t-6.9\t-6.1\t1\t1\r\n")

META = ("Flags: \t1:00\tObservation\n\t\t2:00\tReconstruction\nFilename = x\n"
        "Gage_Name\tGage_ID\tLat\tLon\tElevation [m]\tN_depth\tDepth [m]\tR2\n"
        "Минусинск\t29866\t53.7\t91.7\t254\t3\t0.2\t0.4\t0.8\t0.9\t0.8\t0.7\n")


def test_observed_only_drops_reconstructions_and_missing(tmp_path):
    p = tmp_path / "29866_53.7_91.7.txt"; p.write_bytes(FILE.encode())
    obs = read_tran_tg(p)
    assert set(obs.flag) == {1} and len(obs) == 3                       # 0.2 m on days 2-3, 0.4 m on day 3
    assert obs[obs.depth_m == 0.2].soil_t.tolist() == [-6.8, -6.9]
    assert len(read_tran_tg(p, observed_only=False)) == 5                # day-1 reconstructions kept on request


def test_metadata_parses_depths(tmp_path):
    p = tmp_path / "Metadata_Tg.txt"; p.write_text(META, encoding="utf-8")
    m = read_tran_metadata(p).iloc[0]
    assert m.gage_id == "29866" and m.lat == 53.7 and m.depths == [0.2, 0.4, 0.8]
