# Seismic Record Selection

Number of records: **3**

| # | Name | Event | Mw | Rjb (km) | Vs30 (m/s) | PGA (g) | SF | Scaled PGA (g) |
|---|------|-------|----|----------|------------|---------|----|---------------|
| 1 | SYN00 | Synth-0 | 6.20 | 10.1 | 200 | 0.316 | 2.945 | 0.930 |
| 2 | SYN01 | Synth-1 | 7.17 | 39.5 | 200 | 0.381 | 2.934 | 1.117 |
| 3 | SYN06 | Synth-6 | 6.81 | 41.7 | 270 | 0.126 | 4.000 | 0.504 |

## Normative validation

- **code**: EC8 §3.2.3.1
- **T1**: 0.6
- **T_range**: [0.12, 1.2]
- **n_records**: 3
- **n_required**: 3
- **cr1_n_records_ok**: True
- **cr2_mean_90pct_ok**: False
- **cr2_min_ratio**: 0.4303
- **cr3_individual_50pct_ok**: False
- **cr3_min_ratio_individual**: 0.2417
- **deficit_periods**: [0.23, 0.274, 0.296, 0.318, 0.34, 0.362, 0.384, 0.407, 0.429, 0.451]
- **all_criteria_ok**: False
- **all_criteria_ok_scope**: mandatory_only
- **mandatory_criteria**: ('cr1_n_records_ok', 'cr2_mean_90pct_ok')
- **advisory_criteria**: ('cr3_individual_50pct_ok',)
- **advisory_ok**: False
- **recommendation**: 7 records recommended for using mean (not max) responses
