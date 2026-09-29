import numpy as np
import xarray as xr
from coldvine.masks import cell_mean_elevation, elevation_mask


def fake_etopo():
    lat = np.arange(50.0, 52.0 + 1e-9, 1 / 60)
    lon = np.arange(90.0, 92.0 + 1e-9, 1 / 60)
    z = np.where(lon[None, :] < 91.0, 300.0, 900.0) * np.ones((len(lat), 1))   # west low, east high
    return xr.DataArray(z, dims=("latitude", "longitude"), coords={"latitude": lat, "longitude": lon})


def test_cell_mean_elevation_and_mask():
    e = fake_etopo()
    z = cell_mean_elevation([51.0], [90.5, 91.5], e, 0.5)
    assert np.allclose(z, [[300.0, 900.0]])
    m = elevation_mask([51.0], [90.5, 91.5], e, 0.5, 500)
    assert m.values.tolist() == [[True, False]] and m.attrs["max_elevation_m"] == 500


def test_cell_straddling_the_step_gets_the_mean_and_none_keeps_all():
    e = fake_etopo()
    z = cell_mean_elevation([51.0], [91.0], e, 1.0)                  # half low, half high
    assert 550 < z[0, 0] < 650
    assert elevation_mask([51.0], [91.0], e, 1.0, None).values.all()
