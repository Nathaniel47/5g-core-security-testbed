# Data report

Synthetic windows captured from the lab. 10 s windows; `boundary` windows lie within 10 s of an attack edge and `embargo` windows sit between time blocks of the split; neither is scored.

## Counts

| run_id    | label                 | split   |   windows |
|:----------|:----------------------|:--------|----------:|
| benign_01 | benign                | embargo |        12 |
| benign_01 | benign                | test    |       141 |
| benign_01 | benign                | train   |       414 |
| benign_01 | benign                | val     |       134 |
| storm_01  | A1_registration_storm | embargo |         3 |
| storm_01  | benign                | embargo |         6 |
| storm_01  | benign                | test    |        12 |
| storm_01  | benign                | train   |        28 |
| storm_01  | benign                | val     |         6 |
| storm_01  | boundary              | embargo |         3 |
| storm_01  | boundary              | train   |         1 |

## Benign feature distributions (train+val+test windows, no boundary)

|                     |   mean |   50% |   95% |   max |
|:--------------------|-------:|------:|------:|------:|
| reg_req             |   1.08 |     1 |   4   |     7 |
| reg_succ            |   1.08 |     1 |   4   |     7 |
| reg_fail            |   0    |     0 |   0   |     0 |
| reg_periodic        |   0    |     0 |   0   |     0 |
| reg_mobility        |   0    |     0 |   0   |     0 |
| auth_req            |   1.08 |     1 |   4   |     7 |
| auth_fail_resync    |   0    |     0 |   0   |     0 |
| auth_fail_mac       |   0    |     0 |   0   |     0 |
| auth_fail_other     |   0    |     0 |   0   |     0 |
| auth_reject         |   0    |     0 |   0   |     0 |
| conf_update         |   1.08 |     1 |   4   |     7 |
| pdu_req             |   2.16 |     2 |   8   |    14 |
| pdu_succ            |   2.16 |     2 |   8   |    14 |
| n4_est_req          |   0    |     0 |   0   |     0 |
| gtp_in_pkts         |   0    |     0 |   0   |     0 |
| gtp_out_pkts        |   0    |     0 |   0   |     0 |
| ran_ue              |   4.73 |     3 |  13   |    23 |
| amf_sessions        |   4.83 |     3 |  13   |    26 |
| gnb_count           |   1    |     1 |   1   |     1 |
| smf_sessions        |   4.86 |     3 |  12.7 |    26 |
| upf_sessions        |   4.83 |     3 |  13   |    26 |
| registered_subs     |   4.62 |     3 |  13   |    22 |
| ev_amf_reg_complete |   1.08 |     1 |   4   |     6 |
| ev_amf_reg_reject   |   0    |     0 |   0   |     0 |
| ev_amf_auth_fail    |   0    |     0 |   0   |     0 |
| ev_amf_unknown_sub  |   0    |     0 |   0   |     0 |
| ev_udr_unknown_sub  |   0    |     0 |   0   |     0 |
| ev_amf_new_ue       |   0    |     0 |   0   |     0 |
| ev_amf_dereg        |   1.07 |     1 |   4   |     7 |
| ev_smf_pdu_create   |   1.08 |     1 |   4   |     6 |
| ev_smf_pdu_release  |   1.07 |     1 |   4   |     7 |
| ev_amf_warning      |   3.88 |     3 |  12   |    69 |
| ev_smf_warning      |   0    |     0 |   0   |     0 |
| ev_udr_warning      |   0    |     0 |   0   |     0 |
| ev_amf_error        |   0    |     0 |   0   |     0 |
| ev_smf_error        |   0    |     0 |   0   |     0 |
| distinct_ids_amf    |   2.69 |     2 |   7   |    66 |

## Sample records

Benign:

| window_start              |   reg_req |   auth_fail_resync |   ran_ue |   pdu_succ |   ev_amf_reg_complete |   distinct_ids_amf |   ev_amf_warning |
|:--------------------------|----------:|-------------------:|---------:|-----------:|----------------------:|-------------------:|-----------------:|
| 2026-12-04 06:04:40+00:00 |         0 |                  0 |      1   |          0 |                     0 |                  0 |                0 |
| 2026-12-04 06:04:50+00:00 |         1 |                  0 |      2   |          2 |                     1 |                  1 |                3 |
| 2026-12-04 06:05:00+00:00 |         0 |                  0 |      2   |          0 |                     0 |                  0 |                0 |
| 2026-12-04 06:05:10+00:00 |         0 |                  0 |      2   |          0 |                     0 |                  0 |                0 |
| 2026-12-04 06:05:20+00:00 |         1 |                  0 |      2.5 |          2 |                     1 |                  1 |                3 |

Attack windows:

| window_start              | label                 |   reg_req |   auth_fail_resync |   ran_ue |   pdu_succ |   ev_amf_reg_complete |   distinct_ids_amf |   ev_amf_warning |
|:--------------------------|:----------------------|----------:|-------------------:|---------:|-----------:|----------------------:|-------------------:|-----------------:|
| 2026-12-04 13:16:00+00:00 | A1_registration_storm |        42 |                  1 |     61.5 |        118 |                     1 |                  1 |                1 |
| 2026-12-04 13:16:10+00:00 | A1_registration_storm |         0 |                  0 |     61   |          2 |                     1 |                  1 |                3 |
| 2026-12-04 13:16:20+00:00 | A1_registration_storm |         1 |                  0 |     62   |          2 |                     0 |                  0 |                0 |

## Sanity check: benign vs A1_registration_storm

ROC AUC of the best single raw features (1.0 means a plain threshold separates them perfectly):

|                 |   auc |
|:----------------|------:|
| smf_sessions    |     1 |
| amf_sessions    |     1 |
| registered_subs |     1 |
| upf_sessions    |     1 |
| ran_ue          |     1 |

## Quality problems found

- 20 features are constant in benign data and carry no signal: reg_fail, reg_periodic, reg_mobility, auth_fail_resync, auth_fail_mac, auth_fail_other, auth_reject, n4_est_req, gtp_in_pkts, gtp_out_pkts, gnb_count, ev_amf_reg_reject, ev_amf_auth_fail, ev_amf_unknown_sub, ev_udr_unknown_sub, ev_amf_new_ue, ev_smf_warning, ev_udr_warning, ev_amf_error, ev_smf_error
- 15 feature pairs are almost duplicates (|r| > 0.98): amf_sessions~ran_ue, amf_sessions~registered_subs, amf_sessions~smf_sessions, amf_sessions~upf_sessions, auth_req~reg_req, conf_update~reg_succ, ev_amf_dereg~ev_smf_pdu_release, ev_amf_reg_complete~ev_smf_pdu_create, pdu_req~pdu_succ, ran_ue~registered_subs, ran_ue~smf_sessions, ran_ue~upf_sessions
- missing values after cleaning: 0
- in benign data 0% of registrations log an authentication failure with cause 21 (sequence-number resync). That is normal start-up behaviour of the simulator, not an attack; only cause 20 (MAC failure) is suspicious
- metrics and logs agree on registrations: 804 successes in metrics vs 801 'Registration complete' log lines
- 44% of benign windows contain no registration at all (quiet periods)
