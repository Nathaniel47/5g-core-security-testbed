# Data report

Synthetic windows captured from the lab. 10 s windows; `boundary` windows lie within 10 s of an attack edge and `embargo` windows sit between time blocks of the split; neither is scored.

## Counts

| run_id    | label                       | split   |   windows |
|:----------|:----------------------------|:--------|----------:|
| benign_01 | benign                      | embargo |        12 |
| benign_01 | benign                      | test    |       141 |
| benign_01 | benign                      | train   |       414 |
| benign_01 | benign                      | val     |       134 |
| benign_02 | benign                      | embargo |        12 |
| benign_02 | benign                      | test    |        73 |
| benign_02 | benign                      | train   |       210 |
| benign_02 | benign                      | val     |        66 |
| mix_01    | A1_registration_storm       | val     |         5 |
| mix_01    | A2_bad_credential_flood     | val     |         8 |
| mix_01    | benign                      | val     |        69 |
| mix_01    | boundary                    | val     |         8 |
| mix_02    | A3_unknown_subscriber_flood | val     |         5 |
| mix_02    | A5_pdu_session_flood        | val     |         5 |
| mix_02    | benign                      | val     |        70 |
| mix_02    | boundary                    | val     |         8 |
| mix_03    | A3_unknown_subscriber_flood | val     |         8 |
| mix_03    | A4_register_churn           | val     |         5 |
| mix_03    | benign                      | val     |        70 |
| mix_03    | boundary                    | val     |         8 |
| mix_04    | A4_register_churn           | val     |         8 |
| mix_04    | A5_pdu_session_flood        | val     |         9 |
| mix_04    | benign                      | val     |        65 |
| mix_04    | boundary                    | val     |         8 |
| mix_05    | A1_registration_storm       | val     |         4 |
| mix_05    | A2_bad_credential_flood     | val     |         5 |
| mix_05    | benign                      | val     |        73 |
| mix_05    | boundary                    | val     |         8 |
| mix_06    | A2_bad_credential_flood     | test    |         8 |
| mix_06    | A3_unknown_subscriber_flood | test    |         6 |
| mix_06    | benign                      | test    |        69 |
| mix_06    | boundary                    | test    |         8 |
| mix_07    | A2_bad_credential_flood     | test    |         4 |
| mix_07    | A4_register_churn           | test    |         5 |
| mix_07    | benign                      | test    |        73 |
| mix_07    | boundary                    | test    |         8 |
| mix_08    | A1_registration_storm       | test    |         6 |
| mix_08    | A5_pdu_session_flood        | test    |         9 |
| mix_08    | benign                      | test    |        68 |
| mix_08    | boundary                    | test    |         8 |
| mix_09    | A3_unknown_subscriber_flood | test    |         8 |
| mix_09    | A5_pdu_session_flood        | test    |         6 |
| mix_09    | benign                      | test    |        68 |
| mix_09    | boundary                    | test    |         8 |
| mix_10    | A1_registration_storm       | test    |         3 |
| mix_10    | A4_register_churn           | test    |         8 |
| mix_10    | benign                      | test    |        72 |
| mix_10    | boundary                    | test    |         8 |

## Benign feature distributions (train+val+test windows, no boundary)

|                     |   mean |   50% |   95% |   max |
|:--------------------|-------:|------:|------:|------:|
| reg_req             |   1.34 |   1   |  5    |   8   |
| reg_succ            |   1.34 |   1   |  4    |   8   |
| reg_fail            |   0.01 |   0   |  0    |  10   |
| reg_periodic        |   0    |   0   |  0    |   0   |
| reg_mobility        |   0    |   0   |  0    |   0   |
| auth_req            |   1.36 |   1   |  5    |  37   |
| auth_fail_resync    |   0    |   0   |  0    |   0   |
| auth_fail_mac       |   0    |   0   |  0    |   0   |
| auth_fail_other     |   0    |   0   |  0    |   0   |
| auth_reject         |   0    |   0   |  0    |   0   |
| conf_update         |   1.34 |   1   |  4    |   8   |
| pdu_req             |   2.67 |   2   |  8    |  16   |
| pdu_succ            |   2.67 |   2   |  8    |  16   |
| n4_est_req          |   0    |   0   |  0    |   0   |
| gtp_in_pkts         |   0    |   0   |  0    |   0   |
| gtp_out_pkts        |   0    |   0   |  0    |   0   |
| ran_ue              |   7.36 |   5   | 28    |  68   |
| amf_sessions        |  10.6  |   5   | 41.05 |  74   |
| gnb_count           |   1    |   1   |  1    |   1   |
| smf_sessions        |  12.71 |   5   | 54.5  |  68.5 |
| upf_sessions        |  11.11 |  10.5 | 25    |  36   |
| registered_subs     |  10.87 |   5   | 43.5  |  56   |
| ev_amf_reg_complete |   1.33 |   1   |  4    |   8   |
| ev_amf_reg_reject   |   0.01 |   0   |  0    |  10   |
| ev_amf_auth_fail    |   0    |   0   |  0    |   0   |
| ev_amf_unknown_sub  |   0    |   0   |  0    |   0   |
| ev_udr_unknown_sub  |   0    |   0   |  0    |   0   |
| ev_amf_new_ue       |   0    |   0   |  0    |   1   |
| ev_amf_dereg        |   1.31 |   1   |  4    |  10   |
| ev_smf_pdu_create   |   1.33 |   1   |  4    |   8   |
| ev_smf_pdu_release  |   1.33 |   1   |  4    |  10   |
| ev_amf_warning      |   4.63 |   3   | 14    |  69   |
| ev_smf_warning      |   0.44 |   0   |  4    |  14   |
| ev_udr_warning      |   0    |   0   |  0    |   1   |
| ev_amf_error        |   0.04 |   0   |  0    |  64   |
| ev_smf_error        |   0.02 |   0   |  0    |   7   |
| distinct_ids_amf    |   3.18 |   2   |  8    |  66   |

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

| window_start              | label                   |   reg_req |   auth_fail_resync |   ran_ue |   pdu_succ |   ev_amf_reg_complete |   distinct_ids_amf |   ev_amf_warning |
|:--------------------------|:------------------------|----------:|-------------------:|---------:|-----------:|----------------------:|-------------------:|-----------------:|
| 2026-12-04 17:14:40+00:00 | A2_bad_credential_flood |        10 |                  0 |     10.5 |          9 |                     4 |                 10 |               14 |
| 2026-12-04 17:14:50+00:00 | A2_bad_credential_flood |        14 |                  0 |     12   |         11 |                     5 |                 15 |               42 |
| 2026-12-04 17:15:00+00:00 | A2_bad_credential_flood |         3 |                  0 |     11   |          2 |                     0 |                 10 |               32 |
| 2026-12-04 17:15:10+00:00 | A2_bad_credential_flood |         7 |                  0 |      8.5 |          0 |                     2 |                 10 |               10 |
| 2026-12-04 17:15:20+00:00 | A2_bad_credential_flood |        10 |                  0 |      4   |          4 |                     0 |                 10 |               28 |

## Sanity check: benign vs A1_registration_storm

ROC AUC of the best single raw features (1.0 means a plain threshold separates them perfectly):

|                 |   auc |
|:----------------|------:|
| upf_sessions    | 0.964 |
| ran_ue          | 0.947 |
| registered_subs | 0.902 |
| amf_sessions    | 0.902 |
| smf_sessions    | 0.886 |

## Sanity check: benign vs A2_bad_credential_flood

ROC AUC of the best single raw features (1.0 means a plain threshold separates them perfectly):

|                  |   auc |
|:-----------------|------:|
| auth_req         | 0.966 |
| ev_amf_warning   | 0.953 |
| distinct_ids_amf | 0.952 |
| auth_fail_mac    | 0.94  |
| auth_reject      | 0.94  |

## Sanity check: benign vs A3_unknown_subscriber_flood

ROC AUC of the best single raw features (1.0 means a plain threshold separates them perfectly):

|                    |   auc |
|:-------------------|------:|
| ev_udr_unknown_sub |     1 |
| ev_amf_unknown_sub |     1 |
| ev_udr_warning     |     1 |
| ev_amf_new_ue      |     1 |
| reg_fail           |     1 |

## Sanity check: benign vs A4_register_churn

ROC AUC of the best single raw features (1.0 means a plain threshold separates them perfectly):

|                  |   auc |
|:-----------------|------:|
| ev_amf_warning   | 0.907 |
| reg_req          | 0.879 |
| auth_req         | 0.847 |
| distinct_ids_amf | 0.845 |
| pdu_succ         | 0.834 |

## Sanity check: benign vs A5_pdu_session_flood

ROC AUC of the best single raw features (1.0 means a plain threshold separates them perfectly):

|                   |   auc |
|:------------------|------:|
| upf_sessions      | 0.854 |
| amf_sessions      | 0.806 |
| smf_sessions      | 0.787 |
| registered_subs   | 0.719 |
| ev_smf_pdu_create | 0.715 |

## Quality problems found

- 12 features are constant in benign data and carry no signal: reg_periodic, reg_mobility, auth_fail_resync, auth_fail_mac, auth_fail_other, auth_reject, n4_est_req, gtp_in_pkts, gtp_out_pkts, ev_amf_auth_fail, ev_amf_unknown_sub, ev_udr_unknown_sub
- 9 feature pairs are almost duplicates (|r| > 0.98): amf_sessions~smf_sessions, conf_update~reg_req, conf_update~reg_succ, ev_amf_dereg~ev_smf_pdu_release, ev_amf_error~gnb_count, ev_amf_reg_complete~ev_smf_pdu_create, pdu_req~pdu_succ, reg_req~reg_succ, registered_subs~smf_sessions
- missing values after cleaning: 0
- in benign data 0% of registrations log an authentication failure with cause 21 (sequence-number resync). That is normal start-up behaviour of the simulator, not an attack; only cause 20 (MAC failure) is suspicious
- metrics and logs agree on registrations: 2343 successes in metrics vs 2326 'Registration complete' log lines
- 37% of benign windows contain no registration at all (quiet periods)
