# Data folder

| File | Meaning |
|---|---|
| `raw/public_plant_log.csv` | public Aloe vera dataset, 30-minute resampled, 672 rows |
| `raw/public_plant_log_metadata.json` | source, licence, citation, resampling details |
| `raw/mock_log.csv` | simulated readings written by `sample.py` (development example) |
| `raw/hardware_log.csv` | real readings from `hardware_logger.py` (created when run) |
| `processed/soil_clean.csv` | cleaned and denoised series |
| `processed/soil_scaled.csv` | min-max normalised channels |
| `processed/scaler_params.json` | min/max used for scaling |
| `processed/descriptive_stats.csv` | mean, std, min, median, max |
| `processed/metrics_*.json` | model error metrics |

The reported models use `raw/public_plant_log.csv`. It is a public dataset
from the `firefly-cpp/smart-agriculture-datasets` repository (CC BY-SA 4.0),
not a measurement collected by the project's own Raspberry Pi. The source
five-second records were averaged to 30-minute samples and the raw moisture
channel was linearly rescaled to a 0-100 relative index. See
`raw/public_plant_log_metadata.json` for the exact source, citation and
scaling limits.

Keep `raw/hardware_log.csv` separate from the public dataset; it is only
evidence that the real ADS1115 acquisition path works.
