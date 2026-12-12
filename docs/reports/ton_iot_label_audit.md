# Label audit: ton_iot

Built 2026-12-12 22:56:28 from commit `d87a9ed`, 64 captures, labeler settings `{'processed_csv': 'data/raw/ton_iot/processed', 'window_s': 1.0}`.

**Incomplete captures.** Truncated files are used up to the cut (or left out, listed as skipped); re-download them to restore the missing traffic:

- `injection_normal1.pcap`: truncated: 1,717,418 complete records, then last record cut at byte 841,801,268: needs 1516, 444 left
- `injection_normal4.pcap`: truncated: 658,118 complete records, then last record cut at byte 290,704,443: needs 1516, 949 left
- `MITM_normal2.pcap`: truncated: 13,594,939 complete records, then last record cut at byte 1,480,581,085: needs 68, 19 left
- `MITM_normal3.pcap`: truncated: 3,767,740 complete records, then last record cut at byte 422,830,017: needs 68, 47 left
- `normal_DDoS_2.pcap`: truncated: 8,603,901 complete records, then last record cut at byte 843,616,169: needs 76, 71 left
- `normal_DoS_1.pcap`: truncated: 1,088,124 complete records, then last record cut at byte 678,882,657: needs 1516, 655 left
- `password_normal1.pcap`: truncated: 2,351,034 complete records, then last record cut at byte 560,091,071: needs 523, 49 left
- `normal_9.pcap`: truncated: 1,855,136 complete records, then last block cut at byte 1,068,773,164: needs 548, 212 left
- `normal_IoT_2.pcap`: truncated: 2,639,871 complete records, then last record cut at byte 1,056,194,493: needs 76, 51 left
- `normal_IoT_3.pcap`: truncated: 2,728,860 complete records, then last record cut at byte 1,066,663,749: needs 447, 171 left

Flows seen: 42,902,324  ·  labelled: 42,901,956  ·  dropped: 368

## Flows per class (all labelled flows, before de-dup and caps)

| class | flows | official CSV | ratio |
|---|---:|---:|---:|
| scanning | 16,262,428 |  |  |
| ddos | 9,399,683 |  |  |
| xss | 5,517,326 |  |  |
| password | 4,606,789 |  |  |
| dos | 3,399,326 |  |  |
| normal | 1,919,565 |  |  |
| injection | 1,229,750 |  |  |
| backdoor | 510,338 |  |  |
| ransomware | 54,388 |  |  |
| mitm | 2,363 |  |  |

## Shards written (after time-blocked split, de-dup and caps)

| class | train | val | test | natural train | natural val | natural test |
|---|---:|---:|---:|---:|---:|---:|
| normal | 50,000 | 50,000 | 50,000 | 397,756 | 85,521 | 84,942 |
| scanning | 50,000 | 16,336 | 21,387 | 1,410,973 | 302,351 | 302,351 |
| dos | 50,000 | 12,498 | 14,633 | 87,852 | 18,826 | 18,826 |
| ddos | 50,000 | 30,767 | 16,085 | 2,377,406 | 509,444 | 509,444 |
| ransomware | 18,350 | 3,756 | 3,791 | 20,248 | 4,339 | 4,339 |
| backdoor | 11,395 | 2,442 | 2,442 | 11,395 | 2,442 | 2,442 |
| injection | 50,000 | 14,391 | 25,535 | 393,378 | 84,295 | 84,295 |
| xss | 50,000 | 40,162 | 27,001 | 1,677,728 | 359,513 | 359,513 |
| password | 50,000 | 15,355 | 21,892 | 1,269,859 | 272,113 | 272,113 |
| mitm | 1,223 | 262 | 262 | 1,223 | 262 | 262 |

Split: time-blocked 70/15/15 over distinct sequences of each (recording, class) in order of first appearance; each sequence kept once, in the earliest split it occurs in. Sampling: per class and split: one flow per capture, then the cap shared out in proportion to each capture's natural count; tensors from the flow's own capture's reservoir. Each written flow carries `weight` = occurrences the flow stands for (its sequence's repeats in its split) x distinct flows of its (capture, class, split) / flows written: weighted metrics estimate natural-proportion metrics.

Natural flows with repeats (what `weight` sums to), per split: train 39,162,867, val 1,727,106, test 1,982,845

## Classes left out (too few distinct flows to train on and measure)

None.

## Identical inputs with different labels (label noise / irreducible error)

19,758 of 10,904,322 distinct inputs occur under more than one label. Written-eligible flows affected: train 34,478, val 3,085, test 3,324.

| class | train | val | test |
|---|---:|---:|---:|
| normal | 5,402 | 561 | 597 |
| scanning | 648 | 240 | 328 |
| dos | 1,253 | 69 | 45 |
| ddos | 2,174 | 489 | 827 |
| ransomware | 417 | 17 | 15 |
| backdoor | 452 | 0 | 1 |
| injection | 9,301 | 862 | 747 |
| xss | 3,692 | 179 | 148 |
| password | 11,083 | 636 | 598 |
| mitm | 56 | 32 | 18 |

Most common label sets (distinct inputs):

- injection | password: 8,905
- normal | xss: 3,988
- normal | password: 1,557
- ddos | dos: 1,201
- ddos | injection: 766
- password | scanning: 450
- backdoor | ransomware: 443
- ddos | password: 424
- injection | normal | password: 397
- ddos | injection | password: 381
- ddos | scanning: 370
- injection | normal: 165
- normal | scanning: 101
- ddos | normal: 91
- ddos | injection | scanning: 64
- dos | scanning: 45
- ddos | injection | normal: 42
- injection | scanning: 41
- ddos | injection | normal | password: 39
- ddos | normal | password: 30

## CSV join check (plan 2.3: match rate > 90%; confusion with the IP-range rule)

- flows matched to a CSV row: 29,664,678 of 42,891,658 joinable flows (69.2%; 42,901,956 labelled in all)
- nearest rows disagreed (tie rule applied): 0
- of those, IP-range rule gives the same class: 29,664,474 (100.0%)

| CSV class vs IP-range rule | flows |
|---|---:|
| csv match; ip-range agrees | 29,664,474 |
| csv match; ip-range said None | 204 |

## Label reasons (which rule decided)

| reason | flows |
|---|---:|
| csv match; ip-range agrees | 29,664,474 |
| csv: no row; ip-range: attacker endpoint | 12,447,977 |
| csv: no row; ip-range: no attacker endpoint | 766,747 |
| csv: no row; ip-range: normal capture | 11,888 |
| ip-range: arp | 10,377 |
| csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) | 368 |
| ip-range: arp with a spoofing MAC (claims >= 3 IPs) | 289 |
| csv match; ip-range said None | 204 |

## Per capture

| capture | label | packets | flows | labelled | dropped | fraction dropped |
|---|---|---:|---:|---:|---:|---:|
| injection_normal1.pcap | injection | 1,717,418 | 396,489 | 396,489 | 0 | 0.000 |
| injection_normal2.pcap | injection | 2,000,000 | 426,165 | 426,165 | 0 | 0.000 |
| injection_normal3.pcap | injection | 1,536,414 | 312,565 | 312,565 | 0 | 0.000 |
| injection_normal4.pcap | injection | 658,118 | 136,659 | 136,659 | 0 | 0.000 |
| MITM_normal1.pcap | mitm | 8,240,128 | 175,274 | 175,274 | 0 | 0.000 |
| MITM_normal2.pcap | mitm | 13,594,939 | 378,238 | 378,238 | 0 | 0.000 |
| MITM_normal3.pcap | mitm | 3,767,740 | 202,197 | 202,197 | 0 | 0.000 |
| MITM_normal4.pcap | mitm | 2,084,329 | 208,094 | 208,094 | 0 | 0.000 |
| normal_backdoor.pcap | backdoor | 2,095,430 | 600,616 | 600,616 | 0 | 0.000 |
| normal_DDoS_1.pcap | ddos | 896,836 | 184,849 | 184,849 | 0 | 0.000 |
| normal_DDoS_10.pcap | ddos | 4,000,000 | 725,156 | 725,156 | 0 | 0.000 |
| normal_DDoS_11.pcap | ddos | 4,000,000 | 736,980 | 736,980 | 0 | 0.000 |
| normal_DDoS_12.pcap | ddos | 3,307,360 | 703,258 | 703,258 | 0 | 0.000 |
| normal_DDoS_2.pcap | ddos | 8,603,901 | 1,944,058 | 1,944,058 | 0 | 0.000 |
| normal_DDoS_3.pcap | ddos | 4,000,000 | 716,585 | 716,585 | 0 | 0.000 |
| normal_DDoS_4.pcap | ddos | 4,000,000 | 783,467 | 783,467 | 0 | 0.000 |
| normal_DDoS_5.pcap | ddos | 4,000,000 | 804,600 | 804,600 | 0 | 0.000 |
| normal_DDoS_6.pcap | ddos | 4,000,000 | 730,276 | 730,276 | 0 | 0.000 |
| normal_DDoS_7.pcap | ddos | 4,000,000 | 727,886 | 727,886 | 0 | 0.000 |
| normal_DDoS_8.pcap | ddos | 4,000,000 | 718,798 | 718,798 | 0 | 0.000 |
| normal_DDoS_9.pcap | ddos | 4,000,000 | 722,189 | 722,189 | 0 | 0.000 |
| normal_DoS_1.pcap | dos | 1,088,124 | 79,088 | 79,088 | 0 | 0.000 |
| normal_DoS_2.pcap | dos | 2,000,000 | 153,072 | 153,072 | 0 | 0.000 |
| normal_DoS_3.pcap | dos | 10,000,000 | 1,351,530 | 1,351,530 | 0 | 0.000 |
| normal_DoS_4.pcap | dos | 8,000,000 | 1,091,461 | 1,091,461 | 0 | 0.000 |
| normal_DoS_5.pcap | dos | 6,171,383 | 842,748 | 842,748 | 0 | 0.000 |
| normal_runsomware1.pcap | ransomware | 357,819 | 40,384 | 40,384 | 0 | 0.000 |
| normal_runsomware2.pcap | ransomware | 1,905,124 | 121,209 | 121,209 | 0 | 0.000 |
| normal_scanning1.pcap | scanning | 625,737 | 81,258 | 81,258 | 0 | 0.000 |
| normal_scanning2.pcap | scanning | 5,361,258 | 3,048,078 | 3,048,078 | 0 | 0.000 |
| normal_scanning3.pcap | scanning | 9,198,385 | 5,616,184 | 5,616,123 | 61 | 0.000 |
| normal_scanning4.pcap | scanning | 6,729,977 | 3,824,406 | 3,824,333 | 73 | 0.000 |
| normal_scanning5.pcap | scanning | 5,051,009 | 2,330,881 | 2,330,730 | 151 | 0.000 |
| normal_scanning6.pcap | scanning | 3,259,683 | 1,642,679 | 1,642,596 | 83 | 0.000 |
| normal_XSS1.pcap | xss | 2,310,144 | 579,444 | 579,444 | 0 | 0.000 |
| normal_XSS10.pcap | xss | 3,120,256 | 774,112 | 774,112 | 0 | 0.000 |
| normal_XSS2.pcap | xss | 3,048,448 | 764,611 | 764,611 | 0 | 0.000 |
| normal_XSS3.pcap | xss | 2,000,000 | 495,163 | 495,163 | 0 | 0.000 |
| normal_XSS4.pcap | xss | 2,000,000 | 497,768 | 497,768 | 0 | 0.000 |
| normal_XSS5.pcap | xss | 2,000,000 | 494,805 | 494,805 | 0 | 0.000 |
| normal_XSS6.pcap | xss | 2,000,000 | 495,978 | 495,978 | 0 | 0.000 |
| normal_XSS7.pcap | xss | 2,000,000 | 493,900 | 493,900 | 0 | 0.000 |
| normal_XSS8.pcap | xss | 2,000,000 | 493,062 | 493,062 | 0 | 0.000 |
| normal_XSS9.pcap | xss | 2,000,000 | 494,980 | 494,980 | 0 | 0.000 |
| password_normal1.pcap | password | 2,351,034 | 586,149 | 586,149 | 0 | 0.000 |
| password_normal2.pcap | password | 4,000,000 | 1,093,428 | 1,093,428 | 0 | 0.000 |
| password_normal3.pcap | password | 4,000,000 | 1,093,633 | 1,093,633 | 0 | 0.000 |
| password_normal4.pcap | password | 4,000,000 | 1,127,660 | 1,127,660 | 0 | 0.000 |
| password_normal5.pcap | password | 2,773,805 | 771,479 | 771,479 | 0 | 0.000 |
| normal_1.pcap | normal | 531,050 | 3,905 | 3,905 | 0 | 0.000 |
| normal_10.pcap | normal | 273,584 | 3,231 | 3,231 | 0 | 0.000 |
| normal_11.pcap | normal | 280,938 | 3,108 | 3,108 | 0 | 0.000 |
| normal_12.pcap | normal | 283,176 | 4,239 | 4,239 | 0 | 0.000 |
| normal_13.pcap | normal | 318,761 | 6,387 | 6,387 | 0 | 0.000 |
| normal_2.pcap | normal | 370,014 | 3,726 | 3,726 | 0 | 0.000 |
| normal_3.pcap | normal | 329,145 | 3,149 | 3,149 | 0 | 0.000 |
| normal_4.pcap | normal | 356,435 | 6,186 | 6,186 | 0 | 0.000 |
| normal_5.pcap | normal | 362,558 | 7,081 | 7,081 | 0 | 0.000 |
| normal_6.pcap | normal | 367,030 | 8,197 | 8,197 | 0 | 0.000 |
| normal_7.pcap | normal | 305,946 | 5,624 | 5,624 | 0 | 0.000 |
| normal_8.pcap | normal | 316,691 | 3,692 | 3,692 | 0 | 0.000 |
| normal_9.pcap | normal | 261,413 | 3,725 | 3,725 | 0 | 0.000 |
| normal_IoT_2.pcap | normal | 2,639,871 | 12,798 | 12,798 | 0 | 0.000 |
| normal_IoT_3.pcap | normal | 2,728,860 | 13,727 | 13,727 | 0 | 0.000 |

## Top endpoint pairs per class (spot hosts that should not be there)

**(dropped)**: `192.168.1.31 <-> 239.255.255.250` 81, `192.168.1.31 <-> 224.0.0.252` 48, `192.168.1.30 <-> 239.255.255.250` 42, `192.168.1.32 <-> 239.255.255.250` 37, `192.168.1.36 <-> 239.255.255.250` 30, `192.168.1.32 <-> 224.0.0.252` 23, `192.168.1.38 <-> 239.255.255.250` 23, `192.168.1.30 <-> 224.0.0.252` 22, `192.168.1.36 <-> 224.0.0.252` 15, `192.168.1.38 <-> 224.0.0.252` 14

**backdoor**: `192.168.1.193 <-> 192.168.1.33` 428,599, `192.168.1.193 <-> 192.168.1.37` 81,547, `121.0.0.42 <-> 192.168.1.37` 49, `103.38.120.36 <-> 192.168.1.33` 48, `192.168.1.1 <-> 192.168.1.33` 13, `192.168.1.33 <-> 52.11.124.117` 12, `192.168.1.37 <-> 52.11.124.117` 12, `192.168.1.1 <-> 192.168.1.37` 10, `192.168.1.37 <-> 34.230.157.88` 7, `192.168.1.33 <-> 34.230.157.88` 6

**ddos**: `192.168.1.184 <-> 192.168.1.30` 2,543,135, `192.168.1.184 <-> 192.168.1.31` 2,465,410, `192.168.1.184 <-> 192.168.1.38` 1,302,002, `192.168.1.152 <-> 192.168.1.31` 602,744, `192.168.1.190 <-> 192.168.1.30` 464,451, `192.168.1.190 <-> 192.168.1.31` 444,187, `192.168.1.1 <-> 192.168.1.30` 317,447, `192.168.1.1 <-> 192.168.1.31` 273,231, `192.168.1.194 <-> 192.168.1.30` 187,528, `192.168.1.194 <-> 192.168.1.31` 152,637

**dos**: `192.168.1.194 <-> 192.168.1.30` 647,391, `192.168.1.193 <-> 192.168.1.30` 647,360, `192.168.1.152 <-> 192.168.1.30` 647,067, `192.168.1.184 <-> 192.168.1.30` 646,941, `192.168.1.190 <-> 192.168.1.30` 646,552, `192.168.1.1 <-> 192.168.1.30` 43,328, `192.168.1.1 <-> 192.168.1.31` 42,190, `176.28.50.165 <-> 192.168.1.30` 13,056, `192.168.1.195 <-> 192.168.1.30` 6,862, `192.168.1.193 <-> 192.168.1.39` 6,331

**injection**: `192.168.1.195 <-> 192.168.1.33` 121,839, `192.168.1.152 <-> 192.168.1.36` 112,303, `192.168.1.190 <-> 192.168.1.36` 108,447, `192.168.1.195 <-> 192.168.1.36` 63,260, `192.168.1.36 <-> 52.59.177.21` 60,197, `192.168.1.184 <-> 192.168.1.33` 52,507, `18.184.104.180 <-> 192.168.1.36` 48,080, `192.168.1.190 <-> 192.168.1.33` 42,662, `192.168.1.152 <-> 192.168.1.33` 42,386, `192.168.1.152 <-> 192.168.1.30` 37,687

**mitm**: `192.168.1.1 <-> 192.168.1.31` 302, `192.168.1.1 <-> 192.168.1.34` 229, `192.168.1.34 <-> 40.90.190.179` 79, `101.119.11.17 <-> 192.168.1.31` 59, `192.168.1.34 <-> 216.58.199.34` 41, `151.101.24.134 <-> 192.168.1.31` 38, `172.217.25.162 <-> 192.168.1.31` 33, `192.168.1.34 <-> 216.58.200.98` 30, `151.101.24.134 <-> 192.168.1.34` 28, `117.18.237.29 <-> 192.168.1.34` 27

**normal**: `192.168.1.1 <-> 192.168.1.195` 876,739, `192.168.1.195 <-> 192.168.1.79` 198,369, `192.168.1.169 <-> 74.125.109.8` 161,248, `192.168.1.180 <-> 192.168.1.190` 112,995, `172.17.0.5 <-> 192.168.1.190` 43,066, `172.17.0.7 <-> 192.168.1.190` 38,767, `192.168.1.255 <-> 192.168.1.79` 37,782, `192.168.1.79 <-> 239.255.255.250` 26,329, `192.168.1.152 <-> 192.168.1.190` 21,682, `192.0.32.59 <-> 192.168.1.180` 15,034

**password**: `192.168.1.195 <-> 192.168.1.32` 2,599,893, `192.168.1.190 <-> 192.168.1.33` 399,724, `192.168.1.190 <-> 192.168.1.32` 388,928, `192.168.1.195 <-> 192.168.1.33` 223,314, `192.168.1.195 <-> 192.168.1.35` 197,752, `192.168.1.152 <-> 192.168.1.33` 111,096, `192.168.1.190 <-> 192.168.1.31` 101,148, `192.168.1.152 <-> 192.168.1.32` 100,370, `192.168.1.190 <-> 192.168.1.30` 93,004, `192.168.1.195 <-> 192.168.1.30` 64,311

**ransomware**: `192.168.1.193 <-> 192.168.1.33` 32,421, `192.168.1.193 <-> 192.168.1.37` 21,935, `13.55.50.68 <-> 192.168.1.37` 13, `192.168.1.33 <-> 203.14.129.10` 13, `192.168.1.37 <-> 34.230.157.88` 3, `192.168.1.33 <-> 34.230.157.88` 3

**scanning**: `192.168.1.180 <-> 192.168.1.32` 1,049,722, `192.168.1.195 <-> 192.168.1.32` 982,304, `192.168.1.31 <-> 192.168.1.49` 792,963, `192.168.1.180 <-> 192.168.1.31` 650,076, `192.168.1.195 <-> 192.168.1.31` 638,772, `192.168.1.180 <-> 192.168.1.30` 619,625, `192.168.1.195 <-> 192.168.1.30` 612,790, `192.168.1.190 <-> 192.168.1.32` 586,818, `192.168.1.169 <-> 192.168.1.32` 547,574, `192.168.1.186 <-> 192.168.1.32` 436,411

**xss**: `192.168.1.195 <-> 192.168.1.39` 458,903, `176.28.50.165 <-> 192.168.1.35` 417,053, `192.168.1.190 <-> 192.168.1.35` 414,484, `192.168.1.195 <-> 192.168.1.35` 406,415, `192.168.1.152 <-> 192.168.1.35` 390,691, `176.28.50.165 <-> 192.168.1.39` 315,388, `192.168.1.190 <-> 192.168.1.39` 303,928, `192.168.1.152 <-> 192.168.1.39` 291,951, `192.168.1.1 <-> 192.168.1.35` 264,231, `18.194.169.124 <-> 192.168.1.35` 208,873

## Random sample per class for manual inspection

### (dropped)

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556029513.937 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 4 | 4 | 1556029515.816 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556038598.121 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556029566.130 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556038686.275 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 4 | 4 | 1556029635.085 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 2 | 2 | 1556029681.100 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556029765.468 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556029780.090 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556029784.131 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556029789.906 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556029791.256 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556029812.959 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556029816.129 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556029820.126 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556029839.051 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556029854.987 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556029863.802 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556029865.193 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556035810.607 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556035818.040 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556038636.181 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 4 | 4 | 1556035835.198 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556035847.178 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556035854.002 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 4 | 4 | 1556035857.603 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556035877.829 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 2 | 2 | 1556035903.062 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556035916.576 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556037737.286 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556035955.454 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556037643.158 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556036009.574 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 1 | 1 | 1556036030.323 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 1 | 1 | 1556036031.585 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556037634.562 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556036264.995 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556036267.783 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556036294.128 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556037664.130 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556038606.347 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556036349.964 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.255 <-> 192.168.1.30 | udp | 2 | 2 | 1556036445.037 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556038567.385 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 255.255.255.255 | udp | 1 | 1 | 1556036447.085 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 255.255.255.255 | udp | 1 | 1 | 1556036448.109 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556036697.468 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556036713.302 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556036732.572 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556037552.349 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556079624.374 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556079634.514 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556084875.146 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556079646.015 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556084758.142 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556079660.548 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556079671.064 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556084371.157 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 1 | 1 | 1556083897.336 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556082908.646 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556082911.421 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556082914.356 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556083942.959 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 4 | 4 | 1556082927.596 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 4 | 4 | 1556082928.669 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 1 | 1 | 1556082942.526 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 2 | 2 | 1556082948.901 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 1 | 1 | 1556082956.065 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 2 | 2 | 1556082962.157 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556083017.996 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556083843.576 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556083048.239 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556083053.059 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556083898.452 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556083081.207 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556084871.291 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556083115.196 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556083131.246 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556083150.274 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 1 | 1 | 1556083152.147 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556084955.229 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556083165.368 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556084290.209 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.255 <-> 192.168.1.30 | udp | 1 | 1 | 1556083183.760 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556083187.513 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 1 | 1 | 1556083198.062 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556083199.045 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556083369.737 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556083948.639 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556083420.125 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556083449.150 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556084840.257 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556083452.045 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 2 | 2 | 1556083493.887 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556083509.458 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 224.0.0.252 | udp | 3 | 3 | 1556083517.307 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556084320.159 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 4 | 4 | 1556083815.631 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556083883.451 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 255.255.255.255 | udp | 2 | 2 | 1556083817.308 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556088788.681 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.38 <-> 224.0.0.252 | udp | 3 | 3 | 1556097708.358 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556091547.866 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556096266.513 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556093418.213 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 255.255.255.255 | udp | 2 | 2 | 1556088872.675 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 255.255.255.255 | udp | 2 | 2 | 1556088873.700 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556096264.133 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.32 <-> 239.255.255.250 | udp | 6 | 6 | 1556089086.123 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556089267.378 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556089267.387 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556089464.777 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556089464.789 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556089540.696 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556091537.179 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 4 | 4 | 1556097695.864 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556091524.955 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096245.183 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096954.398 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096374.160 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 6 | 6 | 1556097679.738 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096337.452 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556089592.060 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096247.647 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556093393.120 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556097274.613 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556089659.201 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556089660.316 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556091559.049 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556089674.198 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556091551.293 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 1 | 1 | 1556097171.049 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096229.105 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556096285.057 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096966.058 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 1 | 1 | 1556096438.064 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556091660.401 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556097582.881 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096979.942 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 2 | 2 | 1556089842.116 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 4 | 4 | 1556089960.828 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556089989.226 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 1 | 1 | 1556090023.348 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556091531.349 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556097066.750 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 224.0.0.252 | udp | 3 | 3 | 1556090045.024 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.31 <-> 239.255.255.250 | udp | 6 | 6 | 1556096226.428 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556090950.505 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 239.255.255.250 | udp | 6 | 6 | 1556093362.211 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning5.pcap | 192.168.1.30 <-> 224.0.0.252 | udp | 3 | 3 | 1556091020.723 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098876.551 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 239.255.255.250 | udp | 6 | 6 | 1556097781.208 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 1 | 1 | 1556098887.059 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 4 | 4 | 1556098870.715 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 6 | 6 | 1556097806.446 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 239.255.255.250 | udp | 4 | 4 | 1556097811.939 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 4 | 4 | 1556097815.075 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 224.0.0.252 | udp | 2 | 2 | 1556097819.096 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 6 | 6 | 1556097822.829 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 239.255.255.250 | udp | 4 | 4 | 1556097826.498 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 224.0.0.252 | udp | 3 | 3 | 1556097830.018 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 4 | 4 | 1556099323.501 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556099083.354 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 5 | 5 | 1556099528.484 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 6 | 6 | 1556097838.775 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098828.186 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 224.0.0.252 | udp | 1 | 1 | 1556097847.813 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 224.0.0.252 | udp | 1 | 1 | 1556097848.481 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 224.0.0.252 | udp | 3 | 3 | 1556097852.183 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 4 | 4 | 1556098849.050 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 224.0.0.252 | udp | 1 | 1 | 1556097857.256 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556099035.403 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 3 | 3 | 1556098725.697 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 239.255.255.250 | udp | 6 | 6 | 1556097869.175 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 224.0.0.252 | udp | 3 | 3 | 1556097889.153 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 3 | 3 | 1556098719.064 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098718.454 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556099067.088 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.33 <-> 239.255.255.250 | udp | 6 | 6 | 1556098067.044 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 6 | 6 | 1556098069.087 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 239.255.255.250 | udp | 6 | 6 | 1556098085.848 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 3 | 3 | 1556098749.490 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 3 | 3 | 1556098909.391 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 4 | 4 | 1556098790.841 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.38 <-> 224.0.0.252 | udp | 3 | 3 | 1556098362.197 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 2 | 2 | 1556098677.955 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.255 <-> 192.168.1.34 | udp | 2 | 2 | 1556098683.840 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.255 <-> 192.168.1.34 | udp | 2 | 2 | 1556098683.926 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 1 | 1 | 1556098727.244 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098688.383 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098688.746 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098693.025 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098699.557 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 3 | 3 | 1556098746.150 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098705.713 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.34 <-> 239.255.255.250 | udp | 6 | 6 | 1556098706.629 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098705.962 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098723.561 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 224.0.0.252 | udp | 3 | 3 | 1556098712.393 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |
| normal_scanning6.pcap | 192.168.1.36 <-> 239.255.255.250 | udp | 6 | 6 | 1556098714.089 | csv: no row; ip-range: attacker multicast/broadcast chatter (dropped) |  |

### backdoor

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556467152.023 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556496763.962 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556515636.924 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556504157.342 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556518874.209 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556441529.038 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556483321.121 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556525470.434 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556443639.594 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556473591.875 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556451596.986 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556453472.698 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556494642.017 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556441034.898 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556494460.549 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556509655.462 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556519737.596 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556497941.145 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556447410.642 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556487226.263 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556523142.332 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556468989.173 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556459850.424 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556509385.036 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556499760.389 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556447706.220 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556469194.312 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556524255.922 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556513317.558 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556462073.166 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556442246.457 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556519570.096 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556465349.436 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556521922.509 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556438257.649 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556483469.590 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556491272.670 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556461767.637 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556504041.140 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556487141.638 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556515904.891 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556528652.781 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556439727.895 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556492696.086 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556512166.671 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556458253.243 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556486074.361 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556521790.838 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556473988.217 | csv match; ip-range agrees |  |
| normal_backdoor.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556461916.168 | csv match; ip-range agrees |  |

### ddos

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556204376.185 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556204025.378 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 9 | 9 | 1556204497.342 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204838.567 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 6 | 6 | 1556204861.785 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204763.836 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204277.165 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 20 | 20 | 1556204565.771 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556203969.610 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556203810.420 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204222.088 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204911.413 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204656.173 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204072.500 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 12 | 12 | 1556203974.795 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204082.585 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556203900.388 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556203763.205 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204314.907 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 3 | 3 | 1556203766.828 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 3 | 3 | 1556204489.392 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204380.267 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 2 | 2 | 1556204513.177 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204598.043 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204551.273 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 3 | 3 | 1556204627.067 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204471.421 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 3 | 3 | 1556203996.343 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 4 | 4 | 1556204653.272 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 5 | 5 | 1556204472.289 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204913.451 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 176.28.50.165 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204539.725 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204605.022 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204789.473 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556204502.262 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556203824.414 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556204647.767 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556204500.945 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556203759.961 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 9 | 9 | 1556204472.088 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556203860.542 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556204380.257 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204284.873 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 4 | 4 | 1556203775.883 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 2 | 2 | 1556204011.389 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556204432.234 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556203844.596 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 2 | 2 | 1556204800.913 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 1 | 1 | 1556203866.478 | csv match; ip-range agrees |  |
| normal_DDoS_1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 2 | 2 | 1556204308.155 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 3 | 3 | 1556241186.361 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 22 | 22 | 1556237587.699 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556239431.520 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556238161.915 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556241054.694 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556240895.431 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556240561.015 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 23 | 23 | 1556239713.179 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556237804.493 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556238233.720 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556240188.681 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556238891.048 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 9 | 9 | 1556238242.323 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 23 | 23 | 1556240110.827 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 5 | 5 | 1556237807.072 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 3 | 3 | 1556239490.181 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556238766.410 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556239233.864 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556240894.818 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556238883.240 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556237445.710 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556240300.397 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 9 | 9 | 1556238683.633 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 2 | 2 | 1556237915.611 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556238350.725 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556237574.651 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556238038.340 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556238390.710 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556240903.217 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556238623.380 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556237703.747 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 3 | 3 | 1556240315.816 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556240348.843 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556238804.448 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556237324.426 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556238349.331 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556237606.292 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 3 | 3 | 1556238550.672 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556238985.446 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556240999.833 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 2 | 2 | 1556238159.172 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556237423.792 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 9 | 9 | 1556240740.976 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556238234.061 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556240752.834 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556240001.936 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_10.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556240772.479 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556240070.804 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556238890.711 | csv match; ip-range agrees |  |
| normal_DDoS_10.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 3 | 3 | 1556237878.563 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556245017.911 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556243453.013 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556243720.352 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556242066.928 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 3 | 3 | 1556242536.909 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 7 | 7 | 1556242467.071 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 5 | 5 | 1556243102.628 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556241973.981 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556243207.684 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556244620.157 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 23 | 23 | 1556241281.608 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 3 | 3 | 1556243743.328 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556242377.449 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556242758.716 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556244617.362 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556243231.473 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 8 | 8 | 1556244430.120 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556244431.891 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 21 | 21 | 1556243787.783 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 8 | 8 | 1556244879.959 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556241583.070 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556244644.231 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556243135.742 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556243144.222 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556242217.719 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556243378.650 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 3 | 3 | 1556241450.516 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556244546.480 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556243927.166 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556242092.581 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556242020.541 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556242282.969 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556244313.537 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556244947.072 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556242842.872 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556242965.988 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556242485.639 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 3 | 3 | 1556245015.081 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 9 | 9 | 1556241513.564 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556244083.608 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556244687.940 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556241246.352 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556242501.870 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556244020.690 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 4 | 4 | 1556241224.044 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556243469.769 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556244098.883 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556242468.614 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556243049.452 | csv match; ip-range agrees |  |
| normal_DDoS_11.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 3 | 3 | 1556242102.634 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 7 | 7 | 1556246926.847 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556247009.504 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556246813.907 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556246775.361 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 7 | 7 | 1556245800.198 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556246942.357 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556248381.584 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556248287.920 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556248214.299 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 3 | 3 | 1556248389.078 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556247939.309 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556248057.007 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.34 | tcp | 3 | 3 | 1556248273.799 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.38 | tcp | 3 | 3 | 1556248531.210 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556247595.899 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556245533.273 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556246386.234 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556246010.594 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556248505.903 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556245956.820 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556246772.192 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 3 | 3 | 1556247668.724 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556246108.818 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 4 | 4 | 1556245943.399 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 9 | 9 | 1556247758.202 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556247353.476 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556246950.974 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 3 | 3 | 1556248748.077 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556245511.061 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 4 | 4 | 1556248677.583 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556247128.199 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 23 | 23 | 1556246886.377 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556247455.386 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556245067.460 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556245391.157 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556246961.440 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.34 | tcp | 3 | 3 | 1556248206.552 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556247518.632 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556246125.861 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556246386.870 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 1 | 1 | 1556247138.038 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 1 | 1 | 1556247203.264 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556248255.149 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.38 | tcp | 3 | 3 | 1556248669.632 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556248098.990 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 1 | 1 | 1556247219.816 | csv: no row; ip-range: attacker endpoint |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.34 | tcp | 3 | 3 | 1556248681.310 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.190 <-> 192.168.1.38 | tcp | 3 | 3 | 1556248528.974 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 4 | 4 | 1556245966.212 | csv match; ip-range agrees |  |
| normal_DDoS_12.pcap | 192.168.1.184 <-> 192.168.1.31 | tcp | 4 | 4 | 1556245497.520 | csv match; ip-range agrees |  |

### dos

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| normal_DoS_1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130522.369 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129797.882 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130002.585 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129692.735 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130503.499 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130649.897 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129699.868 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130618.380 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130091.514 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129768.604 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130351.335 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556130174.273 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130752.950 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129658.645 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556130559.518 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130672.224 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130579.566 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130004.798 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129944.660 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130362.041 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130283.430 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 176.28.50.165 <-> 192.168.1.30 | tcp | 64 | 153 | 1556130571.715 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130047.952 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556130561.849 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130719.540 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130590.677 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130112.061 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130163.463 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 18.195.161.8 <-> 192.168.1.30 | tcp | 64 | 200 | 1556129632.642 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130112.330 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130231.499 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 172.217.167.66 <-> 192.168.1.31 | tcp | 64 | 83 | 1556130729.009 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556130682.166 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.194 <-> 192.168.1.39 | tcp | 64 | 100 | 1556129871.210 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129851.689 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129659.141 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130719.747 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129925.064 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130072.723 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130190.470 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130841.277 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129759.559 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130803.872 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130598.393 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129954.671 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556130363.810 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556130870.667 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556129840.881 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 7 | 7 | 1556130763.940 | csv match; ip-range agrees |  |
| normal_DoS_1.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 4 | 4 | 1556130393.744 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556132479.207 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132246.873 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132447.401 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556133038.056 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132356.399 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556133200.373 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131751.660 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132037.497 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 176.28.50.165 <-> 192.168.1.30 | tcp | 3 | 3 | 1556131021.836 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132011.325 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556133185.887 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132379.915 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132223.411 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131997.156 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132564.025 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131680.981 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132958.639 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556133060.241 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132051.674 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132671.276 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556133163.699 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 4 | 4 | 1556132687.319 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132905.128 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131916.029 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.39 | tcp | 64 | 95 | 1556131342.910 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132432.555 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131893.994 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132624.037 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 2 | 2 | 1556132046.254 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556131857.535 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131515.551 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132115.057 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132956.842 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132982.764 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556133067.796 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131649.304 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132051.460 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132010.935 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132131.710 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132802.339 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131560.732 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131439.606 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131902.875 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132312.860 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132393.663 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131413.036 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132526.955 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556132770.766 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556131396.150 | csv match; ip-range agrees |  |
| normal_DoS_2.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556132051.602 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556144485.966 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556137846.439 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556140931.526 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556143684.603 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556136606.198 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556140791.697 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556140323.419 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556135109.614 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141464.585 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556144073.623 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141454.685 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556139003.359 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556136865.532 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556144469.165 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556140487.870 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141016.687 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141658.126 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556138633.496 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556139163.178 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556134756.323 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556136676.337 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556142312.287 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141878.767 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556136546.573 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556137828.532 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556140948.319 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556134544.033 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556134404.388 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556139769.949 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 176.28.50.165 <-> 192.168.1.30 | tcp | 64 | 201 | 1556136857.062 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141525.712 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556138501.864 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556138960.951 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556139728.286 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556133879.482 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141762.106 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556136735.997 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556142771.736 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556136579.332 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556133610.455 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556137264.121 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556140513.586 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556142869.462 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556144638.461 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556133821.530 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556140460.135 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556137824.025 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556141879.342 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556135502.905 | csv match; ip-range agrees |  |
| normal_DoS_3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556136355.809 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556151609.055 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146915.912 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556151116.245 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146981.451 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 2 | 2 | 1556151440.865 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146602.053 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.39 <-> 35.156.66.156 | tcp | 64 | 200 | 1556146107.111 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556148601.571 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556153597.838 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556152641.152 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556149490.395 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556150237.737 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147392.402 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147140.168 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556150445.659 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147481.411 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146669.617 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147078.711 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556148807.889 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556151257.981 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556148195.919 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556150897.504 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556153135.797 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556145150.147 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146313.822 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146237.862 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556145420.808 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146643.918 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556148434.524 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556151631.377 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147321.929 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556149190.084 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556150305.327 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147378.633 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556149781.595 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556145471.480 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147941.120 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556150728.409 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556151608.397 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556152921.337 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146413.123 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 1 | 1 | 1556148238.389 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.39 | tcp | 64 | 100 | 1556146087.042 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556147942.796 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556147279.900 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.184 <-> 192.168.1.30 | tcp | 2 | 2 | 1556153579.105 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 4 | 4 | 1556148064.630 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556148155.417 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556146018.786 | csv match; ip-range agrees |  |
| normal_DoS_4.pcap | 192.168.1.193 <-> 192.168.1.30 | tcp | 2 | 2 | 1556151426.110 | csv match; ip-range agrees |  |

### injection

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 5 | 5 | 1556173261.456 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 18.184.104.180 <-> 192.168.1.31 | tcp | 13 | 13 | 1556173671.315 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 18.184.104.180 <-> 192.168.1.30 | tcp | 2 | 2 | 1556174730.116 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 8 | 8 | 1556174541.138 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556174244.444 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 18.184.104.180 <-> 192.168.1.31 | tcp | 15 | 15 | 1556173450.874 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556175331.399 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 8 | 8 | 1556175074.248 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 2 | 2 | 1556175741.464 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556174452.163 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 18.184.104.180 <-> 192.168.1.31 | tcp | 15 | 15 | 1556173705.149 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 176.28.50.165 <-> 192.168.1.31 | tcp | 1 | 1 | 1556174715.147 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 18.184.104.180 <-> 192.168.1.30 | tcp | 2 | 2 | 1556174099.798 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.33 <-> 52.59.177.21 | tcp | 15 | 15 | 1556175288.328 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 2 | 2 | 1556174300.493 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556173888.370 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 1 | 1 | 1556176226.622 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.30 <-> 52.59.177.21 | tcp | 2 | 2 | 1556172757.197 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556174645.249 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 6 | 6 | 1556173772.336 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 2 | 2 | 1556174915.869 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 176.28.50.165 <-> 192.168.1.30 | tcp | 1 | 1 | 1556172850.487 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556175576.997 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 7 | 7 | 1556174118.132 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556174681.901 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 1 | 1 | 1556175488.906 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556175801.138 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.33 <-> 52.59.177.21 | tcp | 15 | 15 | 1556175923.834 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556174770.237 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556173751.564 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556173808.688 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556175452.406 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 6 | 6 | 1556174668.511 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556173931.041 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 1 | 1 | 1556173656.200 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 2 | 2 | 1556173258.291 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal1.pcap | 192.168.1.33 <-> 52.59.177.21 | tcp | 1 | 1 | 1556175755.559 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556175629.999 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.30 <-> 52.59.177.21 | tcp | 16 | 16 | 1556171835.993 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556173674.500 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.33 <-> 52.59.177.21 | tcp | 2 | 2 | 1556176057.588 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 18.184.104.180 <-> 192.168.1.30 | tcp | 15 | 15 | 1556173637.167 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 3 | 3 | 1556173891.895 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556173856.879 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556172854.436 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556173544.535 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 8 | 8 | 1556175451.375 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 9 | 9 | 1556175234.853 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556174086.087 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 2 | 2 | 1556174695.648 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.36 | tcp | 14 | 14 | 1556177564.387 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.33 | tcp | 2 | 2 | 1556177453.305 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 9 | 9 | 1556176803.928 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 14 | 14 | 1556181043.568 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 9 | 9 | 1556176626.310 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.33 | tcp | 15 | 15 | 1556181151.908 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.33 <-> 52.59.177.21 | tcp | 15 | 15 | 1556179420.207 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 2 | 2 | 1556177403.577 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 1 | 1 | 1556181129.707 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 176.28.50.165 <-> 192.168.1.36 | tcp | 1 | 1 | 1556181026.012 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 2 | 2 | 1556176697.671 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.36 | tcp | 15 | 15 | 1556179411.049 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 9 | 9 | 1556176703.976 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 10 | 10 | 1556179223.386 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 7 | 7 | 1556181036.654 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.33 | tcp | 2 | 2 | 1556177446.846 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 8 | 8 | 1556180504.870 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 1 | 1 | 1556176685.853 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 8 | 8 | 1556177518.360 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 7 | 7 | 1556177596.458 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556180866.190 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556179602.263 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.36 | tcp | 2 | 2 | 1556180898.670 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 14 | 14 | 1556177657.146 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 2 | 2 | 1556180046.830 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556177980.566 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556176814.216 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 7 | 7 | 1556179601.189 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556177983.334 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.36 | tcp | 15 | 15 | 1556179955.780 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 4 | 4 | 1556179201.668 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 14 | 14 | 1556176715.049 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 3 | 3 | 1556177400.170 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.33 | tcp | 2 | 2 | 1556177097.452 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.33 | tcp | 1 | 1 | 1556180659.762 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.36 | tcp | 2 | 2 | 1556177696.304 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 2 | 2 | 1556176882.416 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 1 | 1 | 1556180053.555 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 2 | 2 | 1556179334.116 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 2 | 2 | 1556180676.036 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 18.184.104.180 <-> 192.168.1.36 | tcp | 15 | 15 | 1556177129.002 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556177985.162 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 9 | 9 | 1556180847.731 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 20 | 20 | 1556177815.692 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556179163.105 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 1 | 1 | 1556179724.836 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal2.pcap | 192.168.1.33 <-> 52.59.177.21 | tcp | 2 | 2 | 1556176751.281 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 16 | 16 | 1556176505.842 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 14 | 14 | 1556176691.609 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 6 | 6 | 1556181356.835 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 1 | 1 | 1556185113.616 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 1 | 1 | 1556183232.870 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 1 | 1 | 1556185835.525 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 1 | 1 | 1556181947.622 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 22 | 22 | 1556183143.666 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 18.184.104.180 <-> 192.168.1.33 | tcp | 1 | 1 | 1556181478.507 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 9 | 9 | 1556181671.578 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 8 | 8 | 1556182642.031 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 15 | 15 | 1556181751.025 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.38 <-> 52.59.177.21 | tcp | 14 | 14 | 1556185829.080 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 1 | 1 | 1556183164.132 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 18.184.104.180 <-> 192.168.1.36 | tcp | 1 | 1 | 1556182703.551 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 10 | 10 | 1556182480.746 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556183614.041 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 1 | 1 | 1556182842.242 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 14 | 14 | 1556185153.652 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 19 | 19 | 1556183127.145 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556182223.461 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.36 <-> 52.59.177.21 | tcp | 15 | 15 | 1556184875.772 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 2 | 2 | 1556181985.112 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 7 | 7 | 1556181646.435 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 2 | 2 | 1556181524.778 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 1 | 1 | 1556182097.322 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 2 | 2 | 1556184951.401 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.36 | udp | 4 | 4 | 1556183683.611 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 2 | 2 | 1556181644.245 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 3 | 3 | 1556185555.586 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 1 | 1 | 1556182608.441 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 176.28.50.165 <-> 192.168.1.33 | tcp | 1 | 1 | 1556184948.728 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 18.184.104.180 <-> 192.168.1.33 | tcp | 1 | 1 | 1556181605.395 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.35 <-> 52.59.177.21 | tcp | 15 | 15 | 1556185479.917 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 2 | 2 | 1556182202.406 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 2 | 2 | 1556181562.350 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 2 | 2 | 1556183768.505 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556184106.432 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556184104.621 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 7 | 7 | 1556184581.375 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 1 | 1 | 1556185476.611 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 20 | 20 | 1556183379.797 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 1 | 1 | 1556183769.123 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 2 | 2 | 1556181546.007 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.35 <-> 52.59.177.21 | tcp | 1 | 1 | 1556185860.224 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 20 | 20 | 1556182657.257 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 19 | 19 | 1556181423.745 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 10 | 10 | 1556181885.442 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556185502.684 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556183607.421 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 2 | 2 | 1556182635.592 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.184 <-> 192.168.1.36 | tcp | 18 | 18 | 1556183132.764 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.33 <-> 52.59.177.21 | tcp | 14 | 14 | 1556182509.830 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 1 | 1 | 1556186794.434 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal4.pcap | 192.168.1.38 <-> 52.59.177.21 | tcp | 15 | 15 | 1556186472.776 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 11 | 11 | 1556186501.197 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.168.1.38 | tcp | 1 | 1 | 1556187173.225 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 20 | 20 | 1556187148.866 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 4 | 4 | 1556186765.592 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.38 <-> 52.59.177.21 | tcp | 2 | 2 | 1556186318.720 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.38 <-> 52.59.177.21 | tcp | 1 | 1 | 1556186852.053 | csv: no row; ip-range: attacker endpoint |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186761.332 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 18 | 18 | 1556187146.068 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 1 | 1 | 1556185987.390 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 1 | 1 | 1556186160.789 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 1 | 1 | 1556186961.939 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 8 | 8 | 1556186884.695 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 7 | 7 | 1556186192.278 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.35 | tcp | 8 | 8 | 1556186399.299 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.168.1.38 | tcp | 2 | 2 | 1556186793.536 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 2 | 2 | 1556185993.169 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 8 | 8 | 1556187058.101 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186765.077 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.35 | tcp | 15 | 15 | 1556186245.354 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 18.184.104.180 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186015.690 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186564.029 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 1 | 1 | 1556186950.515 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 9 | 9 | 1556186802.021 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.35 <-> 52.59.177.21 | tcp | 14 | 14 | 1556186610.685 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 2 | 2 | 1556186312.574 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186154.685 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 2 | 2 | 1556186661.654 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186150.029 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 8 | 8 | 1556186486.251 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 1 | 1 | 1556186799.684 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 2 | 2 | 1556186286.931 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.35 | tcp | 1 | 1 | 1556187033.148 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.38 | tcp | 2 | 2 | 1556187135.394 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.152 <-> 192.168.1.38 | tcp | 1 | 1 | 1556187074.570 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 2 | 2 | 1556186766.189 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 7 | 7 | 1556186891.498 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 18.184.104.180 <-> 192.168.1.35 | tcp | 14 | 14 | 1556186197.177 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 7 | 7 | 1556186502.113 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.168.1.38 | tcp | 1 | 1 | 1556186477.232 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 1 | 1 | 1556187059.591 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186646.138 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.35 <-> 52.59.177.21 | tcp | 15 | 15 | 1556186954.039 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.35 | tcp | 19 | 19 | 1556186243.854 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186175.777 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 7 | 7 | 1556187141.875 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.184 <-> 192.168.1.35 | tcp | 1 | 1 | 1556186746.574 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.38 | tcp | 7 | 7 | 1556187200.177 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.38 <-> 52.59.177.21 | tcp | 1 | 1 | 1556186475.045 | csv: no row; ip-range: attacker endpoint |  |

### mitm

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556540580.348 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 00:0c:29:61:7e:d2 <-> 00:0c:29:b8:b1:74 | arp | 1 | 1 | 1556542202.254 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 172.217.194.154 <-> 192.168.1.34 | tcp | 3 | 3 | 1556540548.733 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 7 | 7 | 1556540524.591 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 00:0c:29:61:7e:d2 <-> 00:0c:29:b8:b1:74 | arp | 1 | 1 | 1556543061.906 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 192.168.1.31 <-> 192.229.237.25 | tcp | 4 | 4 | 1556540443.105 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556541301.035 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 192.168.1.31 <-> 192.229.237.25 | tcp | 2 | 2 | 1556540446.507 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556545010.337 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 8 | 8 | 1556543933.369 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556545144.063 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 101.119.11.11 <-> 192.168.1.31 | tcp | 1 | 1 | 1556540936.069 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.0.78.22 <-> 192.168.1.34 | tcp | 31 | 31 | 1556540534.052 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 192.168.1.34 <-> 52.24.56.107 | tcp | 1 | 1 | 1556540548.878 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 00:0c:29:5b:73:5b <-> ff:ff:ff:ff:ff:ff | arp | 64 | 255 | 1556544043.533 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 151.101.30.49 <-> 192.168.1.34 | tcp | 35 | 35 | 1556540538.058 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 172.217.25.162 <-> 192.168.1.31 | tcp | 1 | 1 | 1556543933.416 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 00:0c:29:b8:b1:74 <-> dc:56:e7:5b:61:41 | arp | 1 | 1 | 1556544584.732 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 104.244.36.20 <-> 192.168.1.34 | tcp | 2 | 2 | 1556540547.501 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 3 | 3 | 1556543045.089 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 101.119.11.17 <-> 192.168.1.31 | tcp | 1 | 1 | 1556544779.089 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 117.18.237.70 <-> 192.168.1.31 | tcp | 4 | 4 | 1556540484.474 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 00:0c:29:28:72:d1 <-> 00:0c:29:5b:73:5b | arp | 1 | 1 | 1556541843.451 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 4 | 4 | 1556540529.502 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 00:0c:29:18:73:fe <-> 00:0c:29:5b:73:5b | arp | 4 | 4 | 1556541247.662 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 43 | 43 | 1556542653.057 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 4 | 4 | 1556540532.317 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 00:0c:29:b8:b1:74 <-> 00:0c:29:db:1d:dc | arp | 1 | 1 | 1556543809.612 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 172.217.25.162 <-> 192.168.1.31 | tcp | 1 | 1 | 1556543932.589 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 151.101.30.49 <-> 192.168.1.34 | tcp | 1 | 1 | 1556540538.886 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 104.244.42.200 <-> 192.168.1.31 | tcp | 1 | 1 | 1556540516.560 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 172.217.25.162 <-> 192.168.1.31 | tcp | 1 | 1 | 1556543932.702 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 4 | 4 | 1556540535.215 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 4 | 4 | 1556540538.459 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 00:0c:29:5b:73:5b <-> ff:ff:ff:ff:ff:ff | arp | 64 | 510 | 1556542859.482 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 101.119.11.17 <-> 192.168.1.31 | tcp | 1 | 1 | 1556545259.093 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 00:0c:29:1a:27:7f <-> 00:0c:29:b8:b1:74 | arp | 1 | 1 | 1556544245.147 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 157.240.8.23 <-> 192.168.1.31 | tcp | 1 | 1 | 1556540499.553 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 00:0c:29:a4:03:f4 <-> 00:0c:29:b8:b1:74 | arp | 2 | 2 | 1556541397.091 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 101.119.11.11 <-> 192.168.1.31 | tcp | 1 | 1 | 1556544299.116 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.168.1.31 <-> 54.187.176.55 | tcp | 1 | 1 | 1556543968.419 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.168.1.34 <-> 52.24.56.107 | tcp | 2 | 2 | 1556540548.878 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556541831.634 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 13.211.4.94 <-> 192.168.1.34 | tcp | 33 | 33 | 1556540536.174 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 00:0c:29:b8:b1:74 <-> 00:0c:29:db:1d:dc | arp | 1 | 1 | 1556540562.058 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 22 | 22 | 1556542265.069 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 101.119.11.11 <-> 192.168.1.31 | tcp | 1 | 1 | 1556541947.353 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 151.101.24.64 <-> 192.168.1.31 | tcp | 10 | 10 | 1556540448.733 | csv match; ip-range agrees |  |
| MITM_normal1.pcap | 101.119.11.17 <-> 192.168.1.31 | tcp | 1 | 1 | 1556544779.088 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal1.pcap | 151.101.24.134 <-> 192.168.1.34 | tcp | 2 | 2 | 1556540548.843 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.0.77.32 <-> 192.168.1.34 | tcp | 46 | 46 | 1556547210.091 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 151.101.64.134 <-> 192.168.1.34 | tcp | 1 | 1 | 1556547344.080 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 4 | 4 | 1556547981.938 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.31 <-> 216.58.199.34 | tcp | 19 | 19 | 1556547120.402 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 172.217.194.157 <-> 192.168.1.34 | tcp | 1 | 1 | 1556547221.860 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 151.101.24.134 <-> 192.168.1.31 | tcp | 2 | 2 | 1556547235.872 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 52.201.27.16 | tcp | 1 | 1 | 1556547240.564 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 4 | 4 | 1556547212.514 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 22 | 22 | 1556548277.663 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 151.101.30.49 <-> 192.168.1.31 | tcp | 42 | 42 | 1556547125.458 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 216.58.200.99 | tcp | 4 | 4 | 1556547216.733 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 216.58.203.109 | tcp | 4 | 4 | 1556547366.789 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 216.58.199.34 | tcp | 1 | 1 | 1556547233.963 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556545969.030 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 151.101.30.2 <-> 192.168.1.34 | tcp | 2 | 2 | 1556547224.370 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 157.240.8.23 <-> 192.168.1.34 | tcp | 2 | 2 | 1556547394.806 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.31 <-> 216.58.199.34 | tcp | 2 | 2 | 1556547136.046 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.169 <-> 192.168.1.34 | icmp | 4 | 4 | 1556548498.986 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 172.217.25.35 <-> 192.168.1.34 | tcp | 23 | 23 | 1556547212.105 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 151.139.128.14 <-> 192.168.1.34 | tcp | 4 | 4 | 1556547235.732 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 4 | 4 | 1556547229.308 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 172.217.25.35 <-> 192.168.1.34 | tcp | 2 | 2 | 1556547212.336 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 104.244.38.20 <-> 192.168.1.34 | tcp | 1 | 1 | 1556547237.999 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 6 | 6 | 1556548505.143 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556546060.811 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 13.35.146.99 <-> 192.168.1.34 | tcp | 2 | 2 | 1556547391.826 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 107.178.254.65 <-> 192.168.1.31 | tcp | 2 | 2 | 1556547313.787 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 3 | 3 | 1556548159.414 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 117.18.237.29 <-> 192.168.1.34 | tcp | 1 | 1 | 1556547470.547 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 40.90.189.152 | tcp | 1 | 1 | 1556546218.420 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 101.119.11.17 <-> 192.168.1.31 | tcp | 1 | 1 | 1556546219.063 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 40.90.189.152 | tcp | 1 | 1 | 1556546229.349 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556547114.443 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 00:00:00:00:00:00 <-> 00:0c:29:b8:b1:74 | arp | 13 | 13 | 1556546814.002 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal2.pcap | 101.119.11.17 <-> 192.168.1.31 | tcp | 1 | 1 | 1556547282.735 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556547114.573 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 151.101.24.64 <-> 192.168.1.31 | tcp | 3 | 3 | 1556547248.892 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 151.101.24.134 <-> 192.168.1.31 | tcp | 1 | 1 | 1556547235.874 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556547119.631 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556547114.585 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 101.119.11.17 <-> 192.168.1.34 | tcp | 4 | 4 | 1556547210.185 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 00:0c:29:b8:b1:74 <-> 78:4f:43:5a:3f:49 | arp | 2 | 2 | 1556546271.587 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal2.pcap | 192.168.1.31 <-> 216.58.203.109 | tcp | 59 | 59 | 1556547130.271 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 157.240.8.35 <-> 192.168.1.34 | tcp | 1 | 1 | 1556547413.096 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 00:0c:29:5b:73:5b <-> 00:0c:29:db:1d:dc | arp | 1 | 1 | 1556546361.369 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 216.58.200.99 | tcp | 1 | 1 | 1556547216.285 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal2.pcap | 192.168.1.186 <-> 192.168.1.34 | icmp | 12 | 12 | 1556546888.657 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556547130.610 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 151.101.24.134 <-> 192.168.1.31 | tcp | 46 | 46 | 1556547120.477 | csv match; ip-range agrees |  |
| MITM_normal2.pcap | 192.168.1.34 <-> 52.34.226.199 | tcp | 1 | 1 | 1556547469.750 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal3.pcap | 101.119.11.11 <-> 192.168.1.34 | tcp | 25 | 25 | 1556548982.412 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 101.119.11.11 <-> 192.168.1.34 | tcp | 1 | 1 | 1556549100.380 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal3.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 6 | 6 | 1556548985.214 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 00:0c:29:b8:b1:74 <-> d4:3b:04:31:39:54 | arp | 51 | 51 | 1556548973.230 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal3.pcap | 192.168.1.34 <-> 74.125.109.8 | icmp | 64 | 210 | 1556548974.076 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 192.168.1.34 <-> 216.58.196.142 | icmp | 64 | 200 | 1556548974.348 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 192.168.1.34 <-> 40.90.189.152 | icmp | 64 | 101 | 1556548989.703 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 192.168.1.195 <-> 192.168.1.34 | icmp | 32 | 32 | 1556549027.090 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 192.168.1.169 <-> 192.168.1.34 | icmp | 10 | 10 | 1556549048.185 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 192.168.1.1 <-> 192.168.1.34 | icmp | 2 | 2 | 1556549052.761 | csv match; ip-range agrees |  |
| MITM_normal3.pcap | 101.119.11.11 <-> 192.168.1.34 | tcp | 1 | 1 | 1556549100.463 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal3.pcap | 192.168.1.34 <-> 52.255.57.151 | icmp | 18 | 18 | 1556549120.585 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.83.74.46 | tcp | 22 | 22 | 1556548065.360 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.83.74.46 | tcp | 1 | 1 | 1556548065.928 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 22 | 22 | 1556548065.518 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548066.025 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.83.74.46 | tcp | 1 | 1 | 1556548066.065 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548066.137 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 22 | 22 | 1556548125.130 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548130.822 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548131.177 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548131.177 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548183.970 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548131.528 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548132.232 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548132.232 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548133.608 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548133.608 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548133.718 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 101.119.11.11 <-> 192.168.1.34 | tcp | 22 | 22 | 1556548045.193 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 101.119.11.11 <-> 192.168.1.34 | tcp | 1 | 1 | 1556548140.073 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 52.114.128.44 | tcp | 22 | 22 | 1556548157.770 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 52.114.128.44 | tcp | 1 | 1 | 1556548158.616 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 52.114.128.44 | tcp | 1 | 1 | 1556548158.839 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 22 | 22 | 1556548158.793 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548159.303 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.1 <-> 192.168.1.34 | udp | 64 | 104 | 1556548039.968 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.1 <-> 192.168.1.34 | icmp | 64 | 3984 | 1556548039.968 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 19 | 19 | 1556548183.405 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548183.859 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548183.969 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 21 | 21 | 1556548247.627 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 00:0c:29:5b:73:5b <-> d4:3b:04:31:39:54 | arp | 4 | 4 | 1556548062.394 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 00:0c:29:18:73:fe <-> 00:0c:29:b8:b1:74 | arp | 1 | 1 | 1556548069.070 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 13.68.93.109 <-> 192.168.1.34 | tcp | 5 | 5 | 1556548190.816 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548223.302 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548220.020 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 22 | 22 | 1556548217.509 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 1 | 1 | 1556548223.185 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548223.302 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 00:0c:29:b8:b1:74 <-> d4:3b:04:31:39:54 | arp | 64 | 182 | 1556548040.865 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 00:0c:29:b8:b1:74 <-> a4:91:b1:1e:57:90 | arp | 64 | 134 | 1556548045.965 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 00:0c:29:b8:b1:74 <-> 00:0c:29:b9:c9:36 | arp | 21 | 21 | 1556548049.829 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 00:0c:29:a4:03:f4 <-> 00:0c:29:b8:b1:74 | arp | 17 | 17 | 1556548049.840 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 00:0c:29:b8:b1:74 <-> dc:56:e7:14:5f:3b | arp | 17 | 17 | 1556548049.851 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548220.022 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 00:0c:29:b8:b1:74 <-> 00:0c:29:db:1d:dc | arp | 17 | 17 | 1556548049.872 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 00:0c:29:5b:73:5b <-> 00:0c:29:b8:b1:74 | arp | 64 | 239 | 1556548049.882 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 2 | 2 | 1556548133.721 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 101.119.11.11 <-> 192.168.1.34 | tcp | 1 | 1 | 1556548140.079 | csv: no row; ip-range: attacker endpoint |  |
| MITM_normal4.pcap | 192.168.1.34 <-> 40.90.190.179 | tcp | 3 | 3 | 1556548159.414 | csv match; ip-range agrees |  |
| MITM_normal4.pcap | d4:3b:04:31:39:54 <-> dc:56:e7:14:5f:3b | arp | 3 | 3 | 1556548182.364 | ip-range: arp with a spoofing MAC (claims >= 3 IPs) |  |

### normal

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556173917.329 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 224.0.0.252 | udp | 2 | 2 | 1556172595.576 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556171686.068 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | udp | 1 | 1 | 1556172839.343 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 149.135.83.111 <-> 192.168.1.190 | udp | 2 | 2 | 1556174303.462 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556176252.893 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 16 | 16 | 1556171758.927 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556173437.414 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556174453.335 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.6 <-> 239.255.255.250 | udp | 3 | 3 | 1556173067.254 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.6 <-> 239.255.255.250 | udp | 2 | 2 | 1556171896.708 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556171879.110 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556171761.255 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 2 | 2 | 1556173741.272 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 172.85.88.4 <-> 192.168.1.190 | udp | 2 | 2 | 1556175120.783 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 205.251.194.167 | udp | 2 | 2 | 1556171807.802 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556176133.355 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 32 | 32 | 1556172296.717 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556173437.139 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.195 | tcp | 46 | 46 | 1556173320.788 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 52.139.250.253 | tcp | 4 | 4 | 1556174054.715 | csv: no row; ip-range: no attacker endpoint |  |
| injection_normal1.pcap | 192.168.1.180 <-> 91.189.94.4 | udp | 8 | 8 | 1556173950.404 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.169 <-> 224.0.0.252 | udp | 2 | 2 | 1556174178.029 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556172838.136 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556174847.475 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556175715.062 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 19 | 19 | 1556175472.553 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556173797.237 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556173387.256 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556171938.077 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 22 | 22 | 1556174454.724 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 00:00:00:00:00:00 <-> 00:0c:29:18:73:fe | arp | 36 | 36 | 1556172962.194 | ip-range: arp |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 7 | 7 | 1556171397.512 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 19 | 19 | 1556175896.833 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556172059.780 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 65.61.188.4 | udp | 2 | 2 | 1556173320.967 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.5.6.30 | udp | 2 | 2 | 1556176388.776 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556175081.459 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.33.14.30 | udp | 2 | 2 | 1556171775.545 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556173678.168 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556174996.468 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.190 <-> 192.168.1.193 | udp | 2 | 2 | 1556173394.764 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.152 <-> 192.168.1.180 | tcp | 2 | 2 | 1556171536.318 | csv: no row; ip-range: no attacker endpoint |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 9 | 9 | 1556175535.098 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556171937.168 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.169 <-> 239.255.255.250 | udp | 3 | 3 | 1556172528.419 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556175535.304 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556171459.175 | csv match; ip-range agrees |  |
| injection_normal1.pcap | 192.168.1.169 <-> 224.0.0.252 | other | 1 | 1 | 1556176249.678 | csv: no row; ip-range: no attacker endpoint |  |
| injection_normal1.pcap | 192.168.1.1 <-> 224.0.0.1 | other | 1 | 1 | 1556171749.046 | csv: no row; ip-range: no attacker endpoint |  |
| injection_normal2.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 17 | 17 | 1556177516.179 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556177334.949 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556177454.661 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 9 | 9 | 1556177814.065 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.17 <-> 224.0.0.252 | udp | 2 | 2 | 1556176716.550 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556177062.381 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 205.251.195.134 | udp | 2 | 2 | 1556176864.342 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 7 | 7 | 1556177061.656 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556178293.387 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 193.0.14.129 | udp | 2 | 2 | 1556181297.230 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 17 | 17 | 1556177154.094 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556181355.142 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556178592.462 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 52.114.74.45 | tcp | 1 | 1 | 1556176510.962 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556179973.240 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556179372.990 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556180632.638 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | udp | 1 | 1 | 1556181232.089 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.180 <-> 192.168.1.190 | udp | 4 | 4 | 1556179973.210 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556177454.628 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556180994.939 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556180394.969 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556180634.001 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 196.216.169.11 | udp | 2 | 2 | 1556178773.215 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556177814.159 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556176794.267 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556178174.387 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.190 <-> 192.168.1.193 | udp | 2 | 2 | 1556177647.546 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 224.0.0.252 | udp | 2 | 2 | 1556176671.637 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556177811.798 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556178900.916 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556178954.142 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556179074.435 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556176981.299 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 16 | 16 | 1556176857.017 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 23 | 23 | 1556181295.846 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 16 | 16 | 1556178233.054 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 32 | 32 | 1556181234.587 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556178712.553 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 7 | 7 | 1556178053.814 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 32 | 32 | 1556178712.688 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556177781.775 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.133 <-> 224.0.0.251 | udp | 2 | 2 | 1556179821.298 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556180153.455 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 8 | 8 | 1556177334.952 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556180992.649 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556178173.646 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556178555.827 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556176433.420 | csv match; ip-range agrees |  |
| injection_normal2.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556177208.741 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 7 | 7 | 1556185853.268 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556182253.117 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 2 | 2 | 1556183034.823 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556181655.456 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 11 | 11 | 1556181954.909 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.193 <-> 239.255.255.250 | other | 2 | 2 | 1556183247.489 | csv: no row; ip-range: no attacker endpoint |  |
| injection_normal3.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556184208.470 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 9 | 9 | 1556185194.139 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 9 | 9 | 1556183994.465 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556185432.617 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556185553.847 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 224.0.0.252 | udp | 2 | 2 | 1556184591.675 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556182312.371 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556185674.504 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556182873.366 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 199.252.143.234 | udp | 2 | 2 | 1556182578.445 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 7 | 7 | 1556182733.138 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556184654.861 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556183334.765 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556184234.802 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556181893.813 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556182673.215 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556184353.123 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 2 | 2 | 1556182615.612 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 19 | 19 | 1556182853.215 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556185373.647 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556181474.013 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556184653.855 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 8 | 8 | 1556185794.534 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 116.66.161.7 <-> 192.168.1.180 | udp | 2 | 2 | 1556182591.494 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | udp | 1 | 1 | 1556183332.146 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 00:0c:29:18:73:fe <-> 00:0c:29:a4:03:f4 | arp | 4 | 4 | 1556181446.488 | ip-range: arp |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556183334.213 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 7 | 7 | 1556184713.385 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556183754.517 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 2 | 2 | 1556183454.933 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556183153.716 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556185192.376 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556183947.452 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556182254.832 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 192.168.1.193 | udp | 2 | 2 | 1556182140.319 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.6 <-> 224.0.0.251 | other | 4 | 4 | 1556182248.615 | csv: no row; ip-range: no attacker endpoint |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556184234.311 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556183812.857 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.190 <-> 205.251.195.199 | udp | 2 | 2 | 1556182361.210 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.193 <-> 192.168.1.195 | tcp | 2 | 2 | 1556182134.182 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556183218.102 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556183876.722 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 172.217.25.46 <-> 192.168.1.193 | tcp | 64 | 103 | 1556181804.146 | csv match; ip-range agrees |  |
| injection_normal3.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556183272.605 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | udp | 1 | 1 | 1556186695.196 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | udp | 1 | 1 | 1556186632.374 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 224.0.0.252 | udp | 2 | 2 | 1556187111.633 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556186272.979 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 8 | 8 | 1556186454.528 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 25 | 25 | 1556186273.241 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 23 | 23 | 1556187173.691 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556186896.807 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556186035.235 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556186923.739 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.180 <-> 192.168.1.190 | udp | 4 | 4 | 1556186392.730 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 32 | 32 | 1556186454.723 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556187178.824 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556186773.721 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 2 | 2 | 1556186277.171 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556186995.082 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556186092.563 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556186273.746 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 18 | 18 | 1556187235.092 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556186095.060 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556186518.317 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 239.255.255.250 | udp | 24 | 24 | 1556186452.049 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556186005.758 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556187117.846 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.26.92.30 | udp | 2 | 2 | 1556186482.772 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | udp | 1 | 1 | 1556186512.098 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 9 | 9 | 1556186934.489 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556186734.706 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.1 <-> 192.168.1.195 | udp | 2 | 2 | 1556185975.260 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556186814.901 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 52.147.9.175 | tcp | 18 | 18 | 1556187071.466 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556186518.743 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.168.159.152 | tcp | 4 | 4 | 1556186102.151 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 9 | 9 | 1556186214.032 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556187114.170 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556186513.442 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556186513.445 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.255 <-> 192.168.1.79 | udp | 1 | 1 | 1556186098.694 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556186693.354 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 2 | 2 | 1556185915.344 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.17 <-> 239.255.255.250 | udp | 4 | 4 | 1556187182.922 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 2 | 2 | 1556185915.133 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 192.168.159.152 | tcp | 4 | 4 | 1556186147.190 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 193.108.91.240 | udp | 2 | 2 | 1556185994.494 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.190 <-> 193.0.14.129 | udp | 2 | 2 | 1556186531.475 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 1 | 1 | 1556187174.315 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.1 <-> 192.168.1.195 | tcp | 1 | 1 | 1556187173.795 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 8 | 8 | 1556186637.802 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.79 <-> 239.255.255.250 | udp | 1 | 1 | 1556186779.763 | csv match; ip-range agrees |  |
| injection_normal4.pcap | 192.168.1.195 <-> 192.168.1.79 | tcp | 8 | 8 | 1556187174.315 | csv match; ip-range agrees |  |

### password

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556289730.955 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556289954.199 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556293360.900 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556298041.601 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 7 | 7 | 1556292512.340 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556292667.906 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 2 | 2 | 1556295787.377 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556290897.473 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 1 | 1 | 1556289018.009 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556297846.689 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 2 | 2 | 1556297567.121 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556292892.048 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.31 <-> 52.59.177.21 | tcp | 1 | 1 | 1556288383.813 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 1 | 1 | 1556292694.264 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556292966.967 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556293823.668 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556289608.050 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 2 | 2 | 1556295496.633 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 3 | 3 | 1556288276.598 | csv: no row; ip-range: attacker endpoint |  |
| password_normal1.pcap | 192.168.1.31 <-> 52.59.177.21 | tcp | 1 | 1 | 1556288382.812 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556292833.062 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556287712.989 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556297329.206 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 9 | 9 | 1556293796.512 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.31 <-> 52.59.177.21 | tcp | 1 | 1 | 1556288407.823 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 2 | 2 | 1556296674.249 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 9 | 9 | 1556286803.404 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556296113.467 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556296847.924 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556289898.712 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 11 | 11 | 1556286532.745 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556289736.149 | csv match; ip-range agrees |  |
| password_normal1.pcap | 176.28.50.165 <-> 192.168.1.30 | tcp | 4 | 4 | 1556289918.101 | csv: no row; ip-range: attacker endpoint |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556297770.434 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556298207.506 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556294079.172 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 6 | 6 | 1556287470.905 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 6 | 6 | 1556293671.758 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556295455.040 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556295184.515 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.31 <-> 52.59.177.21 | tcp | 1 | 1 | 1556288405.836 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 2 | 2 | 1556298014.500 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556291071.887 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 9 | 9 | 1556291959.301 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556291202.451 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 6 | 6 | 1556294143.460 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556297659.805 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 2 | 2 | 1556286839.401 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 2 | 2 | 1556296756.375 | csv match; ip-range agrees |  |
| password_normal1.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 1 | 1 | 1556292149.473 | csv match; ip-range agrees |  |
| password_normal2.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556298339.900 | csv: no row; ip-range: attacker endpoint |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556302035.213 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556307969.182 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556308205.899 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 7 | 7 | 1556300206.660 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 6 | 6 | 1556303008.644 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556298305.626 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 9 | 9 | 1556301124.089 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556299957.991 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 7 | 7 | 1556304293.401 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556307997.857 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556299619.863 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 10 | 10 | 1556300637.602 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556303709.713 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556303570.055 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 3 | 3 | 1556302830.018 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556306422.719 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556302657.293 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556308884.185 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556308881.533 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556299314.086 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556305594.057 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556302372.359 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556307876.256 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 1 | 1 | 1556304467.003 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556300086.156 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556308520.654 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.194 <-> 192.168.1.33 | tcp | 29 | 29 | 1556304681.572 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 8 | 8 | 1556302303.861 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556298886.162 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556307445.431 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 7 | 7 | 1556307778.566 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556303519.066 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556306404.243 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 7 | 7 | 1556306041.543 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 3 | 3 | 1556305683.132 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556306290.054 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 4 | 4 | 1556298270.885 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556304361.065 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 6 | 6 | 1556306169.357 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556300373.440 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556305130.505 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 3 | 3 | 1556305173.969 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 6 | 6 | 1556300184.774 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 7 | 7 | 1556298665.319 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 3 | 3 | 1556305570.270 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556298796.089 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556308455.952 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556302790.352 | csv match; ip-range agrees |  |
| password_normal2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556302929.463 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556318261.506 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556317290.000 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 4 | 4 | 1556316235.128 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 2 | 2 | 1556314609.364 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556319069.050 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556313695.170 | csv match; ip-range agrees |  |
| password_normal3.pcap | 176.28.50.165 <-> 192.168.1.33 | tcp | 1 | 1 | 1556311506.331 | csv: no row; ip-range: attacker endpoint |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556313400.792 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556314245.770 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556313398.041 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556317669.007 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556315452.097 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556319858.221 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556317616.538 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556316450.896 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 9 | 9 | 1556311481.359 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556318320.213 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556312112.361 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 2 | 2 | 1556315679.773 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 4 | 4 | 1556312539.771 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556315122.706 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 4 | 4 | 1556319841.935 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556316252.377 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556312119.193 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 4 | 4 | 1556319620.085 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.184 <-> 192.168.1.33 | tcp | 2 | 2 | 1556318864.698 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556316582.239 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556311397.452 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556319769.879 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 7 | 7 | 1556312802.258 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 7 | 7 | 1556313178.340 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 2 | 2 | 1556319878.792 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556315945.273 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 7 | 7 | 1556309865.258 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556316265.806 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556312130.115 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556311273.959 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 2 | 2 | 1556315369.893 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556318294.032 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 10 | 10 | 1556311036.562 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 8 | 8 | 1556309188.350 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556309547.026 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 11 | 11 | 1556313686.793 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 7 | 7 | 1556319430.255 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556312214.112 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 3 | 3 | 1556318577.071 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 7 | 7 | 1556310952.692 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556319171.069 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556312483.544 | csv match; ip-range agrees |  |
| password_normal3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556319466.454 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.194 <-> 192.168.1.33 | tcp | 2 | 2 | 1556329408.315 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 7 | 7 | 1556329267.282 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556329871.135 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556322543.370 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 1 | 1 | 1556323410.382 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556329230.112 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 7 | 7 | 1556326333.588 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556321661.185 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 7 | 7 | 1556328145.813 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 7 | 7 | 1556323471.480 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556327713.592 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556324205.065 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 7 | 7 | 1556325629.403 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556329034.141 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556327512.480 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556325735.338 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 7 | 7 | 1556325629.689 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 4 | 4 | 1556327697.590 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 1 | 1 | 1556324941.679 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556320259.026 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556324974.060 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556323985.842 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556329890.151 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 7 | 7 | 1556327940.506 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 2 | 2 | 1556326312.407 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556329984.270 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556322849.865 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 7 | 7 | 1556324723.363 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 6 | 6 | 1556320375.320 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 7 | 7 | 1556325391.865 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 2 | 2 | 1556320946.275 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 1 | 1 | 1556323726.099 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556326343.135 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556324699.102 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 9 | 9 | 1556329352.180 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556326123.049 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 3 | 3 | 1556323065.788 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556325083.394 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 3 | 3 | 1556327983.691 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 10 | 10 | 1556329369.825 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 4 | 4 | 1556322959.578 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556327761.482 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556328755.503 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556326972.166 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 2 | 2 | 1556322216.474 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.190 <-> 192.168.1.33 | tcp | 10 | 10 | 1556328301.483 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.33 | tcp | 7 | 7 | 1556329657.804 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 8 | 8 | 1556323148.661 | csv match; ip-range agrees |  |
| password_normal4.pcap | 192.168.1.152 <-> 192.168.1.33 | tcp | 2 | 2 | 1556323159.802 | csv match; ip-range agrees |  |
| password_normal4.pcap | 18.184.104.180 <-> 192.168.1.32 | tcp | 6 | 6 | 1556320139.711 | csv match; ip-range agrees |  |

### ransomware

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556425794.380 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556425505.754 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556425843.587 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556427365.501 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556427166.870 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556427857.785 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556428639.395 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556428988.089 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556429015.357 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 18 | 18 | 1556426108.752 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 8 | 8 | 1556428988.101 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556424500.420 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556428436.765 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556428606.985 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556425495.653 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556426979.679 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556427605.105 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556427845.753 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556425843.582 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556428419.960 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 7 | 7 | 1556427007.687 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556427841.395 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556428203.303 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556428203.267 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556425906.031 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556427857.785 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556426841.459 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556427628.129 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556428639.393 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 1 | 1 | 1556427194.409 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556424880.998 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556427410.367 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556426719.129 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556427037.257 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 1 | 1 | 1556426483.318 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556426719.170 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 5 | 5 | 1556425505.711 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556428623.208 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556424139.694 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556425479.511 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 10 | 10 | 1556427841.361 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556426233.864 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556425794.336 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 64 | 68 | 1556426713.312 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 1 | 1 | 1556425961.655 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556428623.150 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556427410.347 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556427841.457 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556428649.459 | csv match; ip-range agrees |  |
| normal_runsomware1.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556427173.424 | csv match; ip-range agrees |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430546.188 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430560.293 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 1 | 1 | 1556430553.073 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430552.704 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430557.874 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430569.834 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430554.586 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556427857.785 | csv match; ip-range agrees |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430545.508 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 64 | 82 | 1556430545.255 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430548.213 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556430564.895 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556430547.611 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430556.131 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430566.104 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430561.658 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 11 | 11 | 1556430574.670 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556430562.823 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430569.940 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556430550.836 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 7 | 7 | 1556430551.283 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430574.318 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556430570.343 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430550.186 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430558.780 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430558.738 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430567.117 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 1 | 1 | 1556430555.284 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430558.078 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430569.053 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430571.266 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556430576.295 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430561.836 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430568.899 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 5 | 5 | 1556430548.185 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430571.465 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430547.973 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430551.260 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 2 | 2 | 1556428876.991 | csv match; ip-range agrees |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 3 | 3 | 1556427025.187 | csv match; ip-range agrees |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 64 | 82 | 1556430565.240 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430571.228 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 8 | 8 | 1556430570.015 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 64 | 297 | 1556430570.429 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430555.200 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430557.658 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 6 | 6 | 1556430566.422 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 2 | 2 | 1556430546.884 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.33 | tcp | 9 | 9 | 1556430567.018 | csv: no row; ip-range: attacker endpoint |  |
| normal_runsomware2.pcap | 192.168.1.193 <-> 192.168.1.37 | tcp | 9 | 9 | 1556430547.662 | csv: no row; ip-range: attacker endpoint |  |

### scanning

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.30 | tcp | 1 | 1 | 1556024806.731 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.30 <-> 192.168.1.49 | tcp | 1 | 1 | 1556021638.447 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.32 <-> 192.168.1.46 | tcp | 1 | 1 | 1556022089.028 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.1 <-> 192.168.1.32 | udp | 4 | 4 | 1556021920.024 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556022348.866 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556023125.787 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.32 | tcp | 1 | 1 | 1556024858.523 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.32 | tcp | 2 | 2 | 1556023088.423 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.1 <-> 192.168.1.31 | udp | 4 | 4 | 1556024718.632 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.133 <-> 192.168.1.31 | tcp | 1 | 1 | 1556022146.173 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.169 <-> 192.168.1.30 | tcp | 3 | 3 | 1556021448.649 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.30 | tcp | 1 | 1 | 1556022485.710 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 1 | 1 | 1556022261.165 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.30 | tcp | 1 | 1 | 1556022299.958 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556024805.774 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.1 <-> 192.168.1.32 | udp | 4 | 4 | 1556023706.710 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.133 <-> 192.168.1.31 | tcp | 1 | 1 | 1556023226.110 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.133 <-> 192.168.1.31 | tcp | 1 | 1 | 1556021488.361 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556023046.187 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556021512.319 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556023351.318 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556021456.304 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556023137.097 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.30 <-> 192.168.1.49 | tcp | 1 | 1 | 1556024032.714 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.1 <-> 192.168.1.32 | udp | 4 | 4 | 1556024064.645 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556024744.090 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556025108.303 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.30 <-> 192.168.1.49 | tcp | 1 | 1 | 1556023910.616 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.30 <-> 192.168.1.49 | tcp | 1 | 1 | 1556024718.972 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.103 <-> 192.168.1.32 | tcp | 1 | 1 | 1556023482.172 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.133 <-> 192.168.1.31 | tcp | 1 | 1 | 1556023586.308 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.32 | tcp | 1 | 1 | 1556022130.528 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.1 <-> 192.168.1.30 | udp | 4 | 4 | 1556023118.030 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556021455.683 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556023108.935 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556022477.087 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556021524.710 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.103 <-> 192.168.1.32 | tcp | 1 | 1 | 1556023607.748 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.133 <-> 192.168.1.32 | tcp | 1 | 1 | 1556023250.916 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.103 <-> 192.168.1.32 | tcp | 1 | 1 | 1556023096.328 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.30 | tcp | 2 | 2 | 1556023302.135 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.250 <-> 192.168.1.32 | tcp | 2 | 2 | 1556022768.236 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556021548.780 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.30 <-> 192.168.1.49 | tcp | 1 | 1 | 1556022023.636 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556021679.588 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556024149.618 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556024808.682 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556022881.989 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.133 <-> 192.168.1.32 | tcp | 2 | 2 | 1556024098.466 | csv match; ip-range agrees |  |
| normal_scanning1.pcap | 192.168.1.133 <-> 192.168.1.32 | tcp | 1 | 1 | 1556023290.413 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.31 | tcp | 4 | 4 | 1556026182.734 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556027550.452 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.186 <-> 192.168.1.31 | tcp | 1 | 1 | 1556027525.143 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.31 <-> 192.168.1.46 | tcp | 1 | 1 | 1556028257.415 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.32 <-> 192.168.35.230 | tcp | 1 | 1 | 1556027598.822 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.32 <-> 192.168.35.135 | tcp | 1 | 1 | 1556027670.180 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.186 <-> 192.168.1.31 | tcp | 1 | 1 | 1556027714.027 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556028121.881 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556025950.899 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.30 | tcp | 1 | 1 | 1556025620.283 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556025777.910 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556027465.772 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.30 | tcp | 1 | 1 | 1556025595.722 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 2 | 2 | 1556027967.286 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 2 | 2 | 1556027472.321 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.30 | tcp | 1 | 1 | 1556027118.951 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556028220.468 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556025674.222 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.31 | tcp | 1 | 1 | 1556028366.772 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.186 <-> 192.168.1.31 | tcp | 1 | 1 | 1556028446.970 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 2 | 2 | 1556026178.152 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556027489.243 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556027939.267 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.30 <-> 192.168.1.46 | tcp | 1 | 1 | 1556025764.905 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556027467.569 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 7 | 7 | 1556028441.614 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.31 | tcp | 2 | 2 | 1556027765.076 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556025751.520 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.30 | tcp | 1 | 1 | 1556027086.878 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.186 <-> 192.168.1.32 | tcp | 1 | 1 | 1556025805.153 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.186 <-> 192.168.1.32 | tcp | 1 | 1 | 1556027793.727 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556025920.246 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556027197.241 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556027397.482 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.31 | tcp | 1 | 1 | 1556028094.215 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556025688.135 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.30 | tcp | 1 | 1 | 1556026055.643 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556027651.251 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.186 <-> 192.168.1.32 | tcp | 1 | 1 | 1556025876.180 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.30 | tcp | 2 | 2 | 1556026274.422 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 1 | 1 | 1556025793.673 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 3 | 3 | 1556027035.257 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556027723.983 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.133 <-> 192.168.1.32 | tcp | 2 | 2 | 1556025752.855 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556025714.881 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556028252.068 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.193 <-> 192.168.1.32 | tcp | 2 | 2 | 1556028499.599 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556027777.447 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.180 <-> 192.168.1.31 | tcp | 1 | 1 | 1556027603.822 | csv match; ip-range agrees |  |
| normal_scanning2.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556027004.149 | csv match; ip-range agrees |  |
| normal_scanning3.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556029720.211 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556030701.376 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556041619.120 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 1 | 1 | 1556029945.746 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556035853.623 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 1 | 1 | 1556029717.978 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.194 <-> 192.168.1.32 | tcp | 1 | 1 | 1556029358.311 | csv match; ip-range agrees |  |
| normal_scanning3.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556029916.449 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.30 <-> 192.168.1.46 | tcp | 1 | 1 | 1556036059.035 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556038695.861 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556043230.335 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556044288.240 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556037148.993 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.46 | tcp | 1 | 1 | 1556036388.738 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556037432.703 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556041590.881 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.186 <-> 192.168.1.31 | tcp | 1 | 1 | 1556036411.757 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556038054.345 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556035871.208 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556035723.862 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.180 <-> 192.168.1.31 | tcp | 1 | 1 | 1556036491.544 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 3 | 3 | 1556030179.578 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.193 <-> 192.168.1.32 | tcp | 1 | 1 | 1556038349.877 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.35.113 | tcp | 1 | 1 | 1556029087.373 | csv match; ip-range agrees |  |
| normal_scanning3.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 2 | 2 | 1556040731.240 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.35.177 | tcp | 1 | 1 | 1556036161.429 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.186 <-> 192.168.1.32 | tcp | 1 | 1 | 1556037336.303 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556041223.014 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556039978.372 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556039361.950 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556035782.693 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556030009.832 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556036080.019 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556039861.040 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556036602.448 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556039385.554 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.31 <-> 192.168.35.173 | tcp | 1 | 1 | 1556036127.668 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.194 <-> 192.168.1.32 | tcp | 2 | 2 | 1556029818.158 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556028736.802 | csv match; ip-range agrees |  |
| normal_scanning3.pcap | 192.168.1.186 <-> 192.168.1.32 | tcp | 1 | 1 | 1556036439.505 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.193 <-> 192.168.1.32 | tcp | 1 | 1 | 1556038372.429 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.133 <-> 192.168.1.31 | tcp | 1 | 1 | 1556045084.621 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556035804.099 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556035712.805 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556037360.389 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556030195.428 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.180 <-> 192.168.1.31 | tcp | 3 | 3 | 1556036520.035 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556029723.243 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556053267.784 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning3.pcap | 192.168.1.186 <-> 192.168.1.32 | tcp | 1 | 1 | 1556037420.594 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.186 <-> 192.168.1.30 | tcp | 1 | 1 | 1556084679.057 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 192.168.1.79 | tcp | 2 | 2 | 1556076756.170 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.28 <-> 192.168.1.32 | tcp | 2 | 2 | 1556085841.462 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.30 | tcp | 2 | 2 | 1556086170.492 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556082977.882 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 2 | 2 | 1556085946.324 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.193 <-> 192.168.1.31 | tcp | 1 | 1 | 1556076043.569 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556082991.581 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556083257.001 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556083030.102 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.31 | tcp | 2 | 2 | 1556076371.662 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 2 | 2 | 1556077364.247 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556083013.016 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556078458.721 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 192.168.1.49 | tcp | 1 | 1 | 1556082147.383 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556076522.354 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556077282.977 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556083183.427 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556083081.103 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 192.168.35.204 | tcp | 1 | 1 | 1556076038.312 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.194 <-> 192.168.1.31 | tcp | 8 | 8 | 1556086071.920 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556083150.017 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556083276.229 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 192.168.35.130 | tcp | 1 | 1 | 1556076171.724 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 2 | 2 | 1556078675.260 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 192.168.1.79 | tcp | 1 | 1 | 1556076127.641 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 2 | 2 | 1556085941.121 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.194 <-> 192.168.1.32 | tcp | 2 | 2 | 1556079189.052 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.31 <-> 192.168.1.49 | tcp | 1 | 1 | 1556083884.686 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.152 <-> 192.168.1.31 | tcp | 2 | 2 | 1556082894.095 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 192.168.1.49 | tcp | 1 | 1 | 1556084712.860 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556086206.718 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556076321.063 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.169 <-> 192.168.1.32 | tcp | 2 | 2 | 1556083052.281 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.32 <-> 192.168.1.79 | tcp | 2 | 2 | 1556076732.039 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.152 <-> 192.168.1.30 | tcp | 2 | 2 | 1556086139.122 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.180 <-> 192.168.1.30 | tcp | 1 | 1 | 1556086150.437 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556076273.989 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.194 <-> 192.168.1.30 | tcp | 1 | 1 | 1556086113.881 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.194 <-> 192.168.1.32 | tcp | 1 | 1 | 1556085196.721 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.180 <-> 192.168.1.31 | tcp | 1 | 1 | 1556086257.865 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556076619.745 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.194 <-> 192.168.1.32 | tcp | 1 | 1 | 1556085137.565 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.180 <-> 192.168.1.31 | tcp | 1 | 1 | 1556076539.789 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.180 <-> 192.168.1.32 | tcp | 1 | 1 | 1556078453.141 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.30 <-> 192.168.1.49 | tcp | 1 | 1 | 1556084030.734 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.30 | tcp | 1 | 1 | 1556086223.609 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 2 | 2 | 1556085891.866 | csv match; ip-range agrees |  |
| normal_scanning4.pcap | 192.168.1.193 <-> 192.168.1.32 | tcp | 1 | 1 | 1556084086.560 | csv: no row; ip-range: attacker endpoint |  |
| normal_scanning4.pcap | 192.168.1.195 <-> 192.168.1.31 | tcp | 1 | 1 | 1556077058.751 | csv match; ip-range agrees |  |

### xss

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556341493.290 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 8 | 8 | 1556341301.677 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 9 | 9 | 1556344026.649 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 18.194.169.124 <-> 192.168.1.32 | tcp | 1 | 1 | 1556342547.565 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.36 | tcp | 1 | 1 | 1556343871.754 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.36 <-> 52.28.231.150 | tcp | 1 | 1 | 1556343555.940 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 9 | 9 | 1556341716.540 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556342663.443 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556340868.856 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 18.194.169.124 <-> 192.168.1.36 | tcp | 7 | 7 | 1556343529.966 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556343373.755 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.32 <-> 52.28.231.150 | tcp | 9 | 9 | 1556343098.604 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 18.194.169.124 <-> 192.168.1.36 | tcp | 1 | 1 | 1556343841.522 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.36 | tcp | 8 | 8 | 1556342193.279 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556341582.066 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS1.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556343662.570 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556341112.083 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS1.pcap | 18.194.169.124 <-> 192.168.1.32 | tcp | 10 | 10 | 1556344478.137 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 10 | 10 | 1556342916.132 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 18.194.169.124 <-> 192.168.1.36 | tcp | 1 | 1 | 1556343582.821 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556342785.315 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 1 | 1 | 1556342132.651 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556342746.968 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 9 | 9 | 1556344334.983 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 18.194.169.124 <-> 192.168.1.32 | tcp | 7 | 7 | 1556343544.397 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.32 <-> 52.28.231.150 | tcp | 11 | 11 | 1556344381.668 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 10 | 10 | 1556344442.153 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 11 | 11 | 1556342492.209 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556344343.677 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 7 | 7 | 1556344260.857 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.1 <-> 192.168.1.32 | udp | 4 | 4 | 1556343417.600 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556342545.264 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.32 <-> 52.28.231.150 | tcp | 1 | 1 | 1556340922.028 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 11 | 11 | 1556343018.918 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556344462.926 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556341149.206 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556343824.762 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 18.194.169.124 <-> 192.168.1.36 | tcp | 9 | 9 | 1556342698.558 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.36 | tcp | 8 | 8 | 1556344133.828 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 12 | 12 | 1556342893.155 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 12 | 12 | 1556342893.538 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 9 | 9 | 1556343087.203 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556344131.674 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 11 | 11 | 1556343432.877 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556343823.526 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556344408.633 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 9 | 9 | 1556342853.216 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.1 <-> 192.168.1.36 | udp | 4 | 4 | 1556343421.229 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 12 | 12 | 1556341090.397 | csv match; ip-range agrees |  |
| normal_XSS1.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556344399.589 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.1 <-> 192.168.1.39 | udp | 4 | 4 | 1556367185.415 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556367117.776 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 11 | 11 | 1556368194.016 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 11 | 11 | 1556366016.854 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 7 | 7 | 1556366037.995 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 12 | 12 | 1556365376.558 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 1 | 1 | 1556367745.542 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 3 | 3 | 1556368053.246 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 10 | 10 | 1556368351.859 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 2 | 2 | 1556365582.438 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 18.194.169.124 <-> 192.168.1.35 | tcp | 2 | 2 | 1556366000.446 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366867.161 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 3 | 3 | 1556365961.557 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366253.899 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 1 | 1 | 1556367103.708 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 1 | 1 | 1556366975.830 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 1 | 1 | 1556367837.707 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 1 | 1 | 1556365424.776 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.152 <-> 192.168.1.35 | tcp | 13 | 13 | 1556368296.849 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.152 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366882.202 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.1 <-> 192.168.1.35 | udp | 4 | 4 | 1556365755.813 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 14 | 14 | 1556366868.837 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 10 | 10 | 1556365648.394 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.152 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366236.709 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 1 | 1 | 1556368462.484 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 1 | 1 | 1556366944.713 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 18.194.169.124 <-> 192.168.1.35 | tcp | 7 | 7 | 1556365132.198 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 6 | 6 | 1556367775.177 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 8 | 8 | 1556365785.517 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366008.043 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 1 | 1 | 1556365163.146 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.152 <-> 192.168.1.39 | tcp | 1 | 1 | 1556368015.320 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556368305.267 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 1 | 1 | 1556368235.549 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.1 <-> 192.168.1.35 | udp | 4 | 4 | 1556366042.318 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.1 <-> 192.168.1.39 | udp | 4 | 4 | 1556367952.901 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366062.549 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 1 | 1 | 1556365051.787 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.152 <-> 192.168.1.35 | tcp | 1 | 1 | 1556366639.887 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.1 <-> 192.168.1.39 | udp | 4 | 4 | 1556367733.941 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 8 | 8 | 1556367330.000 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 1 | 1 | 1556365723.433 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 8 | 8 | 1556365529.999 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366038.919 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 2 | 2 | 1556368000.943 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 18.194.169.124 <-> 192.168.1.39 | tcp | 1 | 1 | 1556366602.719 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.152 <-> 192.168.1.35 | tcp | 9 | 9 | 1556365029.207 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 10 | 10 | 1556368492.122 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556365573.551 | csv match; ip-range agrees |  |
| normal_XSS10.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 1 | 1 | 1556368460.528 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 192.168.1.1 <-> 192.168.1.32 | udp | 4 | 4 | 1556347141.784 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556346089.602 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 176.28.50.165 <-> 192.168.1.36 | tcp | 1 | 1 | 1556347013.193 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 8 | 8 | 1556346923.817 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556347611.942 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 10 | 10 | 1556347343.978 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556347087.593 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 7 | 7 | 1556345404.979 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556346583.971 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.36 <-> 52.28.231.150 | tcp | 10 | 10 | 1556347731.370 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 16 | 16 | 1556344662.234 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556344704.858 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556345094.961 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556346205.992 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.1 <-> 192.168.1.36 | udp | 4 | 4 | 1556345274.649 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.32 <-> 52.28.231.150 | tcp | 1 | 1 | 1556345645.399 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556345822.405 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 1 | 1 | 1556346809.809 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556346207.936 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 1 | 1 | 1556346442.761 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 1 | 1 | 1556345221.860 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 7 | 7 | 1556345844.251 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.1 <-> 192.168.1.36 | udp | 4 | 4 | 1556344827.956 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556346732.243 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 176.28.50.165 <-> 192.168.1.32 | tcp | 1 | 1 | 1556346643.513 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.36 | tcp | 13 | 13 | 1556345606.525 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 2 | 2 | 1556345194.283 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.1 <-> 192.168.1.36 | udp | 4 | 4 | 1556344626.125 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 192.168.1.32 <-> 52.28.231.150 | tcp | 2 | 2 | 1556346029.507 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.32 <-> 52.28.231.150 | tcp | 1 | 1 | 1556346948.105 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 176.28.50.165 <-> 192.168.1.36 | tcp | 1 | 1 | 1556344598.790 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 1 | 1 | 1556346284.464 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556346845.928 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 6 | 6 | 1556348046.737 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 2 | 2 | 1556347064.171 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 176.28.50.165 <-> 192.168.1.36 | tcp | 10 | 10 | 1556345872.725 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.36 | tcp | 5 | 5 | 1556344744.320 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 192.168.1.1 <-> 192.168.1.32 | udp | 4 | 4 | 1556347268.235 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.36 <-> 52.28.231.150 | tcp | 9 | 9 | 1556344875.748 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556347070.918 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.36 | tcp | 2 | 2 | 1556345647.215 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 1 | 1 | 1556345400.212 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.36 <-> 52.28.231.150 | tcp | 7 | 7 | 1556347522.741 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556344671.048 | csv match; ip-range agrees |  |
| normal_XSS2.pcap | 18.194.169.124 <-> 192.168.1.36 | tcp | 1 | 1 | 1556346336.099 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.32 | tcp | 1 | 1 | 1556346290.530 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 9 | 9 | 1556347725.427 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 18.194.169.124 <-> 192.168.1.36 | tcp | 9 | 9 | 1556346781.323 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.152 <-> 192.168.1.32 | tcp | 9 | 9 | 1556346076.175 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS2.pcap | 192.168.1.195 <-> 192.168.1.32 | tcp | 11 | 11 | 1556345320.264 | csv: no row; ip-range: attacker endpoint |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 3 | 3 | 1556348256.515 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 3 | 3 | 1556349075.186 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 1 | 1 | 1556350375.844 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 1 | 1 | 1556350039.363 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 9 | 9 | 1556349757.405 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.1 <-> 192.168.1.35 | udp | 8 | 8 | 1556349443.506 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 2 | 2 | 1556350552.106 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 1 | 1 | 1556349484.924 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.39 | tcp | 1 | 1 | 1556348702.701 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556349716.741 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.1 <-> 192.168.1.35 | udp | 4 | 4 | 1556348218.333 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 8 | 8 | 1556349423.849 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 18.194.169.124 <-> 192.168.1.39 | tcp | 1 | 1 | 1556348190.501 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 18.194.169.124 <-> 192.168.1.39 | tcp | 10 | 10 | 1556349809.915 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 1 | 1 | 1556350362.619 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 2 | 2 | 1556349343.149 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.1 <-> 192.168.1.39 | udp | 4 | 4 | 1556349402.503 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 8 | 8 | 1556349642.746 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.1 <-> 192.168.1.35 | udp | 4 | 4 | 1556348176.354 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 2 | 2 | 1556348531.849 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.1 <-> 192.168.1.35 | udp | 4 | 4 | 1556350270.869 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 8 | 8 | 1556349408.536 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556349919.974 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556348855.184 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556350127.870 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 7 | 7 | 1556348709.379 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 1 | 1 | 1556348340.896 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.152 <-> 192.168.1.35 | tcp | 1 | 1 | 1556350244.984 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 2 | 2 | 1556350383.609 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 12 | 12 | 1556350529.418 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 7 | 7 | 1556349592.233 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.39 | tcp | 2 | 2 | 1556350481.875 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 1 | 1 | 1556348682.518 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 1 | 1 | 1556348710.402 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 1 | 1 | 1556349341.199 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 2 | 2 | 1556349065.608 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 2 | 2 | 1556348455.723 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 9 | 9 | 1556348421.434 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556348640.498 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 18.194.169.124 <-> 192.168.1.39 | tcp | 9 | 9 | 1556350246.277 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 1 | 1 | 1556348560.138 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 1 | 1 | 1556348639.546 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 1 | 1 | 1556348461.532 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.35 <-> 52.28.231.150 | tcp | 1 | 1 | 1556350392.650 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 5 | 5 | 1556349706.925 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.39 | tcp | 8 | 8 | 1556348963.419 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 1 | 1 | 1556349222.713 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.190 <-> 192.168.1.35 | tcp | 8 | 8 | 1556349616.464 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 192.168.1.195 <-> 192.168.1.35 | tcp | 7 | 7 | 1556349505.059 | csv match; ip-range agrees |  |
| normal_XSS3.pcap | 176.28.50.165 <-> 192.168.1.35 | tcp | 1 | 1 | 1556348583.993 | csv match; ip-range agrees |  |

## Sign-off

- [ ] counts match the official CSV within expectation (explain any gap)
- [ ] the sample per class inspected, mislabels noted above
- [ ] dropped fractions and the reasons table are explained
- [ ] the classes left out and the label-noise table are acceptable

Reviewed by: ____  Date: ____