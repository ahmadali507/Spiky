# Label audit: edge_iiotset

Built 2026-12-12 19:25:56 from commit `d87a9ed`, 24 captures, labeler settings `{}`.

**Incomplete captures.** Truncated files are used up to the cut (or left out, listed as skipped); re-download them to restore the missing traffic:

- `Vulnerability scanner attack.pcap`: truncated: 265,827 complete records, then implausible record length 136,146,411 at byte 111,714,300

Flows seen: 9,984,632  ·  labelled: 9,193,141  ·  dropped: 791,491

## Flows per class (all labelled flows, before de-dup and caps)

| class | flows | official CSV | ratio |
|---|---:|---:|---:|
| Normal | 2,835,460 |  |  |
| DDoS_UDP | 2,694,261 |  |  |
| DDoS_ICMP | 2,255,086 |  |  |
| DDoS_TCP | 1,061,496 |  |  |
| Password | 278,546 |  |  |
| DDoS_HTTP | 20,455 |  |  |
| SQL_injection | 13,211 |  |  |
| Uploading | 11,465 |  |  |
| Port_Scanning | 9,987 |  |  |
| Vulnerability_scanner | 8,061 |  |  |
| XSS | 3,565 |  |  |
| Backdoor | 835 |  |  |
| Ransomware | 574 |  |  |
| OS_Fingerprinting | 137 |  |  |
| MITM | 2 |  |  |

## Shards written (after time-blocked split, de-dup and caps)

| class | train | val | test | natural train | natural val | natural test |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 50,000 | 50,000 | 50,000 | 687,272 | 149,609 | 150,165 |
| DDoS_UDP | 150 | 32 | 32 | 150 | 32 | 32 |
| DDoS_ICMP | 4,343 | 931 | 931 | 4,343 | 931 | 931 |
| DDoS_TCP | 692 | 149 | 149 | 692 | 149 | 149 |
| DDoS_HTTP | 10,752 | 2,304 | 2,304 | 10,752 | 2,304 | 2,304 |
| Port_Scanning | 150 | 32 | 32 | 150 | 32 | 32 |
| OS_Fingerprinting | 58 | 13 | 13 | 58 | 13 | 13 |
| Vulnerability_scanner | 3,022 | 648 | 648 | 3,022 | 648 | 648 |
| SQL_injection | 6,807 | 1,458 | 1,458 | 6,807 | 1,458 | 1,458 |
| XSS | 1,509 | 324 | 324 | 1,509 | 324 | 324 |
| Uploading | 4,543 | 973 | 973 | 4,543 | 973 | 973 |
| Password | 50,000 | 18,080 | 17,980 | 125,800 | 26,957 | 26,957 |
| Backdoor | 516 | 111 | 111 | 516 | 111 | 111 |
| Ransomware | 385 | 82 | 82 | 385 | 82 | 82 |

Split: time-blocked 70/15/15 over distinct sequences of each (recording, class) in order of first appearance; each sequence kept once, in the earliest split it occurs in. Sampling: per class and split: one flow per capture, then the cap shared out in proportion to each capture's natural count; tensors from the flow's own capture's reservoir. Each written flow carries `weight` = occurrences the flow stands for (its sequence's repeats in its split) x distinct flows of its (capture, class, split) / flows written: weighted metrics estimate natural-proportion metrics.

Natural flows with repeats (what `weight` sums to), per split: train 8,789,764, val 185,170, test 185,150

## Classes left out (too few distinct flows to train on and measure)

Rule: fewer than 5 distinct flows in some split.

| class | train | val | test |
|---|---:|---:|---:|
| MITM | 2 | 0 | 0 |

## Identical inputs with different labels (label noise / irreducible error)

547 of 1,213,200 distinct inputs occur under more than one label. Written-eligible flows affected: train 915, val 127, test 108.

| class | train | val | test |
|---|---:|---:|---:|
| Normal | 1 | 0 | 0 |
| DDoS_HTTP | 22 | 8 | 3 |
| Vulnerability_scanner | 19 | 0 | 1 |
| SQL_injection | 18 | 2 | 0 |
| XSS | 7 | 0 | 0 |
| Uploading | 389 | 64 | 41 |
| Password | 16 | 0 | 1 |
| Backdoor | 277 | 48 | 56 |
| Ransomware | 166 | 5 | 6 |

Most common label sets (distinct inputs):

- Backdoor | Uploading: 326
- Ransomware | Uploading: 123
- Backdoor | Ransomware | Uploading: 38
- Backdoor | Ransomware: 16
- DDoS_HTTP | SQL_injection: 9
- DDoS_HTTP | Vulnerability_scanner: 8
- DDoS_HTTP | Password: 7
- DDoS_HTTP | SQL_injection | Vulnerability_scanner: 5
- Password | SQL_injection: 4
- Password | XSS: 2
- DDoS_HTTP | Password | SQL_injection | Uploading | Vulnerability_scanner | XSS: 2
- DDoS_HTTP | Normal | Uploading | Vulnerability_scanner: 1
- Backdoor | DDoS_HTTP | Uploading | Vulnerability_scanner: 1
- Vulnerability_scanner | XSS: 1
- Password | Vulnerability_scanner: 1
- Uploading | XSS: 1
- Uploading | Vulnerability_scanner: 1
- Password | Uploading | XSS: 1

## Label reasons (which rule decided)

| reason | flows |
|---|---:|
| spoofed flood source (attacker MAC -> victim) | 6,010,843 |
| benign capture | 2,835,460 |
| background (multicast / broadcast / link-local) | 474,271 |
| attacker <-> victim | 346,836 |
| no attacker <-> victim endpoint | 317,088 |
| arp, not spoofing | 132 |
| arp spoofing (attacker MAC claims a foreign IP) | 2 |

## Per capture

| capture | label | packets | flows | labelled | dropped | fraction dropped |
|---|---|---:|---:|---:|---:|---:|
| Distance.pcap | Normal | 1,143,948 | 298,344 | 298,344 | 0 | 0.000 |
| Flame_Sensor.pcap | Normal | 1,070,510 | 282,499 | 282,499 | 0 | 0.000 |
| Heart_Rate.pcap | Normal | 170,435 | 44,784 | 44,784 | 0 | 0.000 |
| IR_Receiver.pcap | Normal | 1,308,238 | 341,834 | 341,834 | 0 | 0.000 |
| Modbus.pcap | Normal | 159,514 | 1,382 | 1,382 | 0 | 0.000 |
| Soil_Moisture.pcap | Normal | 1,200,751 | 324,192 | 324,192 | 0 | 0.000 |
| Sound_Sensor.pcap | Normal | 1,513,318 | 397,267 | 397,267 | 0 | 0.000 |
| Temperature_and_Humidity.pcap | Normal | 1,629,749 | 336,651 | 336,651 | 0 | 0.000 |
| Water_Level.pcap | Normal | 2,302,497 | 604,784 | 604,784 | 0 | 0.000 |
| phValue.pcap | Normal | 759,665 | 203,723 | 203,723 | 0 | 0.000 |
| Backdoor_attack.pcap | Backdoor | 24,914 | 1,349 | 835 | 514 | 0.381 |
| DDoS HTTP Flood Attacks.pcap | DDoS_HTTP | 229,142 | 20,485 | 20,455 | 30 | 0.001 |
| DDoS ICMP Flood Attacks.pcap | DDoS_ICMP | 2,914,356 | 2,405,740 | 2,255,086 | 150,654 | 0.063 |
| DDoS TCP SYN Flood Attacks.pcap | DDoS_TCP | 2,020,152 | 1,176,441 | 1,061,496 | 114,945 | 0.098 |
| DDoS UDP Flood Attacks.pcap | DDoS_UDP | 3,215,732 | 3,215,135 | 2,694,261 | 520,874 | 0.162 |
| MITM (ARP spoofing + DNS) Attack.pcap | MITM | 1,229 | 191 | 2 | 189 | 0.990 |
| OS Fingerprinting attack.pcap | OS_Fingerprinting | 1,176 | 204 | 137 | 67 | 0.328 |
| Password attacks.pcap | Password | 1,053,893 | 280,017 | 278,546 | 1,471 | 0.005 |
| Port Scanning attack.pcap | Port_Scanning | 23,329 | 10,851 | 9,987 | 864 | 0.080 |
| Ransomware attack.pcap | Ransomware | 11,030 | 1,327 | 574 | 753 | 0.567 |
| SQL injection attack.pcap | SQL_injection | 51,228 | 13,263 | 13,211 | 52 | 0.004 |
| Uploading attack.pcap | Uploading | 37,644 | 11,516 | 11,465 | 51 | 0.004 |
| Vulnerability scanner attack.pcap | Vulnerability_scanner | 265,827 | 8,363 | 8,061 | 302 | 0.036 |
| XSS attacks.pcap | XSS | 16,215 | 4,290 | 3,565 | 725 | 0.169 |

## Top endpoint pairs per class (spot hosts that should not be there)

**(dropped)**: `0.0.0.0 <-> 224.0.0.1` 421, `192.168.0.128 <-> 224.0.0.251` 415, `fe80::d5a3:549a:3c85:2120 <-> ff02::fb` 395, `fe80::a00:27ff:fe43:73bc <-> ff02::1:ff43:73bc` 378, `fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71` 369, `fe80::95ac:ad86:8154:9e71 <-> ff02::c` 366, `fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120` 365, `fe80::d5a3:549a:3c85:2120 <-> ff02::1:3` 300, `192.168.0.128 <-> 224.0.0.252` 289, `fe80::95ac:ad86:8154:9e71 <-> ff02::1:3` 283

**Backdoor**: `192.168.0.128 <-> 192.168.0.170` 835

**DDoS_HTTP**: `192.168.0.128 <-> 192.168.0.170` 20,455

**DDoS_ICMP**: `132.100.7.191 <-> 192.168.0.128` 2, `183.223.7.160 <-> 192.168.0.128` 2, `192.168.0.128 <-> 93.86.59.143` 2, `192.168.0.128 <-> 211.164.158.51` 2, `192.168.0.128 <-> 211.141.210.250` 2, `192.168.0.128 <-> 52.151.223.0` 2, `112.173.58.111 <-> 192.168.0.128` 2, `106.72.49.132 <-> 192.168.0.128` 2, `124.86.117.171 <-> 192.168.0.128` 2, `192.168.0.128 <-> 240.121.233.7` 2

**DDoS_TCP**: `192.168.0.128 <-> 199.225.26.170` 2, `192.168.0.128 <-> 246.133.153.251` 2, `192.168.0.128 <-> 245.251.149.119` 2, `145.187.148.236 <-> 192.168.0.128` 2, `166.254.21.71 <-> 192.168.0.128` 2, `167.201.187.11 <-> 192.168.0.128` 2, `191.27.221.243 <-> 192.168.0.128` 2, `192.168.0.128 <-> 77.133.239.243` 2, `192.168.0.128 <-> 241.199.71.78` 2, `132.247.234.242 <-> 192.168.0.128` 2

**DDoS_UDP**: `145.200.134.168 <-> 192.168.0.128` 4, `168.101.21.145 <-> 192.168.0.128` 3, `192.168.0.128 <-> 21.149.165.149` 3, `192.168.0.128 <-> 2.165.21.200` 3, `192.168.0.128 <-> 33.66.255.41` 3, `177.167.165.145 <-> 192.168.0.128` 3, `192.168.0.128 <-> 87.255.212.101` 3, `192.168.0.128 <-> 200.102.242.191` 3, `192.168.0.128 <-> 215.200.124.149` 3, `134.226.197.16 <-> 192.168.0.128` 3

**MITM**: `d8:f2:ca:8e:17:69 <-> dc:a6:32:fb:69:b5` 1, `d8:f2:ca:8e:17:69 <-> ff:ff:ff:ff:ff:ff` 1

**Normal**: `192.168.4.30 <-> 192.168.4.73` 603,681, `192.168.6.100 <-> 192.168.6.56` 397,098, `192.168.5.46 <-> 192.168.5.47` 341,648, `192.168.0.101 <-> 192.168.0.128` 330,786, `192.168.8.104 <-> 192.168.8.163` 322,585, `192.168.1.101 <-> 192.168.1.128` 298,192, `192.168.7.55 <-> 192.168.7.62` 282,388, `192.168.2.116 <-> 192.168.2.194` 201,884, `192.168.3.12 <-> 192.168.3.18` 44,046, `192.168.2.1 <-> 192.168.2.116` 1,478

**OS_Fingerprinting**: `192.168.0.128 <-> 192.168.0.170` 137

**Password**: `192.168.0.128 <-> 192.168.0.170` 278,546

**Port_Scanning**: `192.168.0.128 <-> 192.168.0.170` 9,987

**Ransomware**: `192.168.0.128 <-> 192.168.0.170` 574

**SQL_injection**: `192.168.0.128 <-> 192.168.0.170` 13,211

**Uploading**: `192.168.0.128 <-> 192.168.0.170` 11,465

**Vulnerability_scanner**: `192.168.0.128 <-> 192.168.0.170` 8,061

**XSS**: `192.168.0.128 <-> 192.168.0.170` 3,565

## Random sample per class for manual inspection

### (dropped)

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638732903.612 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | icmp | 1 | 1 | 1638734040.229 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.252 | other | 1 | 1 | 1638725258.149 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.101 <-> 192.168.0.128 | tcp | 1 | 1 | 1638723609.509 | no attacker <-> victim endpoint |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 1 | 1 | 1638725255.429 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1638725006.069 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::c | icmp | 1 | 1 | 1638723624.028 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::c | icmp | 2 | 2 | 1638733787.732 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::fb | icmp | 1 | 1 | 1638723624.527 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::24e3:6aff:fe3f:5b07 <-> ff02::1 | icmp | 1 | 1 | 1638726004.963 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.101 <-> 192.168.0.255 | udp | 1 | 1 | 1638734023.855 | no attacker <-> victim endpoint |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::c | icmp | 1 | 1 | 1638724755.495 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 1 | 1 | 1638732786.469 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 1 | 1 | 1638734665.509 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1638724383.909 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638731900.172 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::a00:27ff:fe43:73bc <-> ff02::1:ff43:73bc | icmp | 1 | 1 | 1638734033.682 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::24e3:6aff:fe3f:5b07 <-> ff02::1 | icmp | 1 | 1 | 1638725628.673 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71 | icmp | 1 | 1 | 1638726005.459 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71 | icmp | 1 | 1 | 1638723751.024 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638734785.060 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::a00:27ff:fe43:73bc <-> ff02::1:ff43:73bc | icmp | 1 | 1 | 1638725258.580 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::a00:27ff:fe43:73bc <-> ff02::1:ff43:73bc | icmp | 1 | 1 | 1638724633.446 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.252 | other | 1 | 1 | 1638732778.779 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.252 | other | 1 | 1 | 1638724750.749 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 1 | 1 | 1638732155.429 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | icmp | 1 | 1 | 1638732403.909 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.251 | udp | 1 | 1 | 1638724271.864 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638724625.233 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638724248.943 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1638724629.749 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | icmp | 1 | 1 | 1638732660.389 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638733530.798 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71 | icmp | 1 | 1 | 1638733034.755 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638734534.200 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638732401.895 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::24e3:6aff:fe3f:5b07 <-> ff02::1 | icmp | 1 | 1 | 1638731900.172 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::c | icmp | 1 | 1 | 1638724884.492 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 2 | 2 | 1638733788.069 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | icmp | 1 | 1 | 1638724625.549 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71 | icmp | 1 | 1 | 1638732279.276 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:3 | icmp | 1 | 1 | 1638733036.069 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1638733656.191 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1638733414.309 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 1 | 1 | 1638733036.069 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1638724001.669 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::fb | icmp | 1 | 1 | 1638732155.781 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71 | icmp | 2 | 2 | 1638733413.244 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | icmp | 2 | 2 | 1638732160.549 | background (multicast / broadcast / link-local) |  |
| Backdoor_attack.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1638724503.909 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.1 <-> 192.168.0.128 | udp | 2 | 2 | 1637836558.680 | no attacker <-> victim endpoint |  |
| DDoS HTTP Flood Attacks.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1637836570.039 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::8aa:76ff:fe5a:17dc <-> ff02::1 | icmp | 1 | 1 | 1637836570.039 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 1 | 1 | 1637836570.958 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1637836571.278 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71 | icmp | 1 | 1 | 1637836575.853 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::fb | icmp | 1 | 1 | 1637836577.354 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | icmp | 1 | 1 | 1637836578.558 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::a00:27ff:fe43:73bc <-> ff02::1:ff43:73bc | icmp | 1 | 1 | 1637836575.526 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 216.58.198.74 | tcp | 39 | 39 | 1637836558.754 | no attacker <-> victim endpoint |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 216.58.198.74 | tcp | 1 | 1 | 1637836799.149 | no attacker <-> victim endpoint |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.152 <-> 255.255.255.255 | udp | 64 | 89 | 1637836530.353 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 48:f9:7c:f6:cb:a1 <-> dc:a6:32:fb:69:b5 | arp | 16 | 16 | 1637836563.756 | arp, not spoofing |  |
| DDoS HTTP Flood Attacks.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:3 | icmp | 2 | 2 | 1637836577.853 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::c | icmp | 2 | 2 | 1637836579.353 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 239.255.255.250 | udp | 4 | 4 | 1637836644.923 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 0.0.0.0 <-> 224.0.0.1 | other | 1 | 1 | 1637836695.458 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::8aa:76ff:fe5a:17dc <-> ff02::1 | icmp | 1 | 1 | 1637836695.460 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::1:ff54:9e71 | icmp | 1 | 1 | 1637836697.346 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 224.0.0.251 | other | 1 | 1 | 1637836698.798 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::95ac:ad86:8154:9e71 <-> ff02::fb | icmp | 1 | 1 | 1637836698.844 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::1:ff85:2120 | icmp | 1 | 1 | 1637836699.438 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | icmp | 1 | 1 | 1637836702.078 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | fe80::a00:27ff:fe43:73bc <-> ff02::1:ff43:73bc | icmp | 1 | 1 | 1637836702.174 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 196.200.131.160 | udp | 2 | 2 | 1637836716.843 | no attacker <-> victim endpoint |  |
| DDoS HTTP Flood Attacks.pcap | fe80::d5a3:549a:3c85:2120 <-> ff02::fb | udp | 1 | 1 | 1637836722.109 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 224.0.0.251 | udp | 1 | 1 | 1637836722.109 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 239.255.255.250 | udp | 4 | 4 | 1637836764.923 | background (multicast / broadcast / link-local) |  |
| DDoS HTTP Flood Attacks.pcap | d8:f2:ca:8e:17:69 <-> dc:a6:32:fb:69:b5 | arp | 4 | 4 | 1637836783.666 | arp, not spoofing |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 216.58.198.74 | tcp | 1 | 1 | 1637836799.149 | no attacker <-> victim endpoint |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 225.250.18.111 | icmp | 1 | 1 | 1637792601.012 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 227.65.34.228 | icmp | 1 | 1 | 1637792422.879 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.124.141.79 | icmp | 1 | 1 | 1637792606.982 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 239.174.225.108 | icmp | 1 | 1 | 1637792346.405 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 229.158.189.77 | icmp | 1 | 1 | 1637792477.709 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.101.132.130 | icmp | 1 | 1 | 1637792473.655 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 239.244.99.163 | icmp | 1 | 1 | 1637792414.730 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 227.67.11.249 | icmp | 1 | 1 | 1637792469.557 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 236.153.32.20 | icmp | 1 | 1 | 1637792653.476 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 230.160.73.221 | icmp | 1 | 1 | 1637792575.551 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 231.20.183.212 | icmp | 1 | 1 | 1637792283.018 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.227.166.125 | icmp | 1 | 1 | 1637792556.844 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 231.117.158.112 | icmp | 1 | 1 | 1637792539.275 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 236.33.145.129 | icmp | 1 | 1 | 1637792599.216 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 227.124.158.158 | icmp | 1 | 1 | 1637792604.218 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.93.78.169 | icmp | 1 | 1 | 1637792336.174 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.249.121.242 | icmp | 1 | 1 | 1637792553.263 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 229.211.230.174 | icmp | 1 | 1 | 1637792654.813 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 239.120.141.101 | icmp | 1 | 1 | 1637792349.558 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.49.132.130 | icmp | 1 | 1 | 1637792641.418 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 227.76.211.116 | icmp | 1 | 1 | 1637792648.809 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 229.14.75.111 | icmp | 1 | 1 | 1637792591.030 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 239.235.209.7 | icmp | 1 | 1 | 1637792330.325 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.27.59.101 | icmp | 1 | 1 | 1637792360.889 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 233.0.86.134 | icmp | 1 | 1 | 1637792558.033 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 225.107.12.160 | icmp | 1 | 1 | 1637792364.570 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 236.18.105.32 | icmp | 1 | 1 | 1637792668.093 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.244.73.117 | icmp | 1 | 1 | 1637792511.315 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 233.51.89.151 | icmp | 1 | 1 | 1637792332.612 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 225.86.106.143 | icmp | 1 | 1 | 1637792397.034 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.218.49.145 | icmp | 1 | 1 | 1637792403.638 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 231.27.59.148 | icmp | 1 | 1 | 1637792272.742 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.158.7.221 | icmp | 1 | 1 | 1637792394.767 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.206.176.7 | icmp | 1 | 1 | 1637792499.494 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.72.183.60 | icmp | 1 | 1 | 1637792352.430 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.180.130.122 | icmp | 1 | 1 | 1637792306.429 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.43.152.108 | icmp | 1 | 1 | 1637792651.118 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 227.81.165.184 | icmp | 1 | 1 | 1637792499.190 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 225.162.130.55 | icmp | 1 | 1 | 1637792471.040 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 230.93.48.220 | icmp | 1 | 1 | 1637792387.572 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 236.72.180.51 | icmp | 1 | 1 | 1637792363.398 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 229.79.192.106 | icmp | 1 | 1 | 1637792577.149 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.238.67.155 | icmp | 1 | 1 | 1637792557.960 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.112.93.231 | icmp | 1 | 1 | 1637792658.938 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 238.158.249.158 | icmp | 1 | 1 | 1637792496.188 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 228.180.51.172 | icmp | 1 | 1 | 1637792539.233 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 227.60.117.4 | icmp | 1 | 1 | 1637792540.854 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 239.100.57.122 | icmp | 1 | 1 | 1637792537.976 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 230.79.30.77 | icmp | 1 | 1 | 1637792604.214 | background (multicast / broadcast / link-local) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 239.101.228.202 | icmp | 1 | 1 | 1637792632.232 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 238.77.234.78 | tcp | 1 | 1 | 1637777376.461 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 231.234.83.225 | tcp | 1 | 1 | 1637777271.507 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 225.119.27.166 | tcp | 1 | 1 | 1637777318.570 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.71.211.90 | tcp | 1 | 1 | 1637777084.872 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 234.207.191.1 | tcp | 1 | 1 | 1637777125.041 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 237.174.58.160 | tcp | 1 | 1 | 1637777308.467 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 236.218.170.118 | tcp | 1 | 1 | 1637777320.986 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 230.245.58.25 | tcp | 1 | 1 | 1637777445.430 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.3.87.43 | tcp | 1 | 1 | 1637777446.227 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 226.187.61.242 | tcp | 1 | 1 | 1637777208.550 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 229.239.194.149 | tcp | 1 | 1 | 1637777484.246 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 236.127.199.145 | tcp | 1 | 1 | 1637777024.020 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 229.116.239.206 | tcp | 1 | 1 | 1637777376.796 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 226.166.238.103 | tcp | 1 | 1 | 1637777332.926 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 236.144.242.243 | tcp | 1 | 1 | 1637777100.118 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 236.18.58.249 | tcp | 1 | 1 | 1637777455.283 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.46.172.231 | tcp | 1 | 1 | 1637776962.526 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 230.191.149.200 | tcp | 1 | 1 | 1637777419.074 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 234.123.44.160 | tcp | 1 | 1 | 1637777145.195 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.5.239.239 | tcp | 1 | 1 | 1637777042.331 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 227.191.71.238 | tcp | 1 | 1 | 1637776961.198 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 227.207.250.120 | tcp | 1 | 1 | 1637777350.929 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 234.154.84.199 | tcp | 1 | 1 | 1637777366.512 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 228.121.42.199 | tcp | 1 | 1 | 1637777050.759 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 234.153.241.161 | tcp | 1 | 1 | 1637777152.037 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 236.253.192.92 | tcp | 1 | 1 | 1637777306.032 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 231.32.104.220 | tcp | 1 | 1 | 1637777117.272 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 231.160.146.149 | tcp | 1 | 1 | 1637776973.532 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 231.58.221.214 | tcp | 1 | 1 | 1637777084.563 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 227.239.231.87 | tcp | 1 | 1 | 1637777093.476 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 233.74.31.114 | tcp | 1 | 1 | 1637777273.856 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 227.70.94.43 | tcp | 1 | 1 | 1637777108.186 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 234.191.74.218 | tcp | 1 | 1 | 1637777391.826 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 234.185.247.148 | tcp | 1 | 1 | 1637777451.388 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 225.165.154.252 | tcp | 1 | 1 | 1637777324.642 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 227.26.209.141 | tcp | 1 | 1 | 1637777202.141 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 226.206.120.251 | tcp | 1 | 1 | 1637777108.450 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.227.159.43 | tcp | 1 | 1 | 1637777310.614 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 225.249.181.209 | tcp | 1 | 1 | 1637777084.155 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.78.194.186 | tcp | 1 | 1 | 1637777208.078 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 236.241.10.56 | tcp | 1 | 1 | 1637777313.254 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 226.181.196.147 | tcp | 1 | 1 | 1637777293.193 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.10.115.18 | tcp | 1 | 1 | 1637777383.187 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 225.190.84.227 | tcp | 1 | 1 | 1637777352.881 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.114.253.243 | tcp | 1 | 1 | 1637777226.882 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 239.107.90.92 | tcp | 1 | 1 | 1637777357.463 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 226.34.134.152 | tcp | 1 | 1 | 1637777244.364 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 234.233.198.34 | tcp | 1 | 1 | 1637777463.537 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 227.227.180.109 | tcp | 1 | 1 | 1637777246.016 | background (multicast / broadcast / link-local) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 230.174.151.170 | tcp | 1 | 1 | 1637777047.117 | background (multicast / broadcast / link-local) |  |
| DDoS UDP Flood Attacks.pcap | 191.177.22.16 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792985.751 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 48.196.181.12 | icmp | 1 | 1 | 1637792977.670 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 198.126.232.138 | icmp | 1 | 1 | 1637792946.178 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 24.174.149.10 | icmp | 1 | 1 | 1637793167.850 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 236.224.220.104 | udp | 1 | 1 | 1637792946.179 | background (multicast / broadcast / link-local) |  |
| DDoS UDP Flood Attacks.pcap | 104.255.252.172 <-> 192.168.0.128 | icmp | 1 | 1 | 1637793163.351 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 241.227.80.185 | icmp | 1 | 1 | 1637792835.127 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 38.103.184.155 | icmp | 1 | 1 | 1637792938.120 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 105.6.43.146 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792852.453 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 228.143.236.202 | udp | 1 | 1 | 1637793040.095 | background (multicast / broadcast / link-local) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 202.239.9.35 | icmp | 1 | 1 | 1637793168.682 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 231.121.150.85 | udp | 1 | 1 | 1637793171.209 | background (multicast / broadcast / link-local) |  |
| DDoS UDP Flood Attacks.pcap | 156.153.150.165 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792954.450 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 252.14.125.153 | icmp | 1 | 1 | 1637793193.422 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 143.98.49.253 <-> 192.168.0.128 | icmp | 1 | 1 | 1637793142.891 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 228.57.249.102 | udp | 1 | 1 | 1637793194.831 | background (multicast / broadcast / link-local) |  |
| DDoS UDP Flood Attacks.pcap | 154.64.153.128 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792912.102 | no attacker <-> victim endpoint |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 228.103.141.168 | udp | 1 | 1 | 1637792897.618 | background (multicast / broadcast / link-local) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 239.133.138.236 | udp | 1 | 1 | 1637792947.064 | background (multicast / broadcast / link-local) |  |
| DDoS UDP Flood Attacks.pcap | 160.2.13.181 <-> 192.168.0.128 | icmp | 1 | 1 | 1637793012.024 | no attacker <-> victim endpoint |  |

### Backdoor

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733550.289 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638723519.146 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732288.670 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638725082.073 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734623.069 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732869.349 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638725202.409 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734764.139 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733190.543 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 126 | 1638723549.992 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732639.109 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732478.879 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733060.329 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733379.939 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732388.773 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638725001.759 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732438.829 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732238.619 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732839.319 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733470.043 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638723709.347 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734734.109 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638723729.369 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732668.729 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732848.929 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733220.583 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733461.103 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638724219.932 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733782.029 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638723799.444 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733651.582 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734542.759 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733170.480 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638723839.489 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638725713.702 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734382.369 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734763.439 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732268.655 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734733.299 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732048.399 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638724490.519 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638724109.803 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638733230.589 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638723939.599 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638734392.382 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638725683.669 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732298.303 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732568.629 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638732478.499 | attacker <-> victim |  |
| Backdoor_attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638724520.550 | attacker <-> victim |  |

### DDoS_HTTP

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1637836665.271 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 20 | 20 | 1637836635.378 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1637836694.518 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1637836552.292 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 20 | 20 | 1637836567.049 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 19 | 19 | 1637836597.483 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836716.939 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1637836704.951 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 69 | 1637836651.708 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637836585.056 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1637836665.838 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1637836747.587 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1637836658.847 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1637836627.286 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1637836696.385 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836758.247 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836759.509 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836757.222 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1637836746.982 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 71 | 1637836564.474 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 67 | 1637836651.866 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 71 | 1637836548.117 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637836757.915 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 22 | 22 | 1637836565.133 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 40 | 40 | 1637836532.050 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1637836539.612 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836758.415 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1637836745.850 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1637836541.525 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637836694.962 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 11 | 11 | 1637836641.548 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 58 | 58 | 1637836639.356 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836758.477 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637836560.471 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1637836670.013 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1637836627.713 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1637836595.236 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836758.040 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1637836750.357 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1637836713.265 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836650.001 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637836540.477 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836758.238 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1637836753.563 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 67 | 1637836606.869 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637836560.697 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836758.435 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836766.157 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 21 | 21 | 1637836738.246 | attacker <-> victim |  |
| DDoS HTTP Flood Attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1637836539.231 | attacker <-> victim |  |

### DDoS_ICMP

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 57.55.21.51 | icmp | 1 | 1 | 1637792515.150 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 18.162.86.41 <-> 192.168.0.128 | icmp | 2 | 2 | 1637792323.264 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 218.69.220.238 | icmp | 1 | 1 | 1637792608.078 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 165.213.253.125 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792345.978 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 59.172.158.221 | icmp | 1 | 1 | 1637792604.841 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 152.43.183.60 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792366.636 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 90.124.165.167 | icmp | 1 | 1 | 1637792378.608 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 121.129.148.35 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792355.795 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 132.55.51.209 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792668.138 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 211.145.134.5 | icmp | 2 | 2 | 1637792325.766 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 93.240.206.158 | icmp | 1 | 1 | 1637792655.610 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 89.0.34.6 | icmp | 2 | 2 | 1637792578.012 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 250.108.69.93 | icmp | 1 | 1 | 1637792357.345 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 93.180.195.89 | icmp | 1 | 1 | 1637792352.216 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 33.12.112.57 | icmp | 2 | 2 | 1637792536.209 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 30.107.100.184 | icmp | 1 | 1 | 1637792351.387 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 176.108.130.253 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792596.646 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 197.52.253.211 | icmp | 1 | 1 | 1637792654.012 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 86.242.108.171 | icmp | 1 | 1 | 1637792653.229 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 69.72.7.153 | icmp | 1 | 1 | 1637792538.250 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 164.188.240.132 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792374.116 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 93.49.1.152 | icmp | 1 | 1 | 1637792664.318 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 101.41.47.186 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792348.724 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 189.117.32.242 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792603.523 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 172.32.188.33 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792372.090 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 172.160.33.173 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792602.927 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 93.167.11.202 | icmp | 1 | 1 | 1637792603.068 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 220.100.223.202 | icmp | 1 | 1 | 1637792367.862 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 141.238.7.14 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792546.241 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 52.249.151.55 | icmp | 2 | 2 | 1637792317.311 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 134.213.229.145 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792557.761 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 94.95.106.20 | icmp | 1 | 1 | 1637792614.766 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 213.118.221.172 | icmp | 1 | 1 | 1637792552.180 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 197.163.114.2 | icmp | 1 | 1 | 1637792661.604 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 18.145.143.123 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792424.030 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 172.7.212.209 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792378.626 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 93.42.77.90 | icmp | 1 | 1 | 1637792504.054 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 27.132.65.103 | icmp | 1 | 1 | 1637792545.581 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 30.225.250.160 | icmp | 1 | 1 | 1637792591.470 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 158.52.191.68 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792659.954 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 72.233.33.72 | icmp | 1 | 1 | 1637792373.679 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 253.172.141.111 | icmp | 1 | 1 | 1637792436.874 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 69.26.56.90 | icmp | 1 | 1 | 1637792357.947 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 58.132.180.42 | icmp | 1 | 1 | 1637792665.922 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 166.211.49.213 <-> 192.168.0.128 | icmp | 2 | 2 | 1637792632.217 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 125.116.76.240 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792355.684 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 112.173.58.111 <-> 192.168.0.128 | icmp | 2 | 2 | 1637792272.841 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 132.67.166.101 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792478.586 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 153.211.213.9 <-> 192.168.0.128 | icmp | 1 | 1 | 1637792553.797 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS ICMP Flood Attacks.pcap | 192.168.0.128 <-> 7.106.189.213 | icmp | 1 | 1 | 1637792498.958 | spoofed flood source (attacker MAC -> victim) |  |

### DDoS_TCP

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 83.237.104.234 | tcp | 2 | 2 | 1637777033.307 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 68.167.11.187 | tcp | 2 | 2 | 1637777381.192 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 73.94.232.84 | tcp | 2 | 2 | 1637777117.884 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 92.234.227.167 | tcp | 2 | 2 | 1637777072.298 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 149.25.239.225 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777234.080 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 77.238.25.194 | tcp | 1 | 1 | 1637777264.049 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 27.245.43.145 | tcp | 2 | 2 | 1637777316.915 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 25.180.103.120 | tcp | 2 | 2 | 1637777022.704 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 192.21.21.164 | tcp | 1 | 1 | 1637777222.711 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 130.23.167.199 <-> 192.168.0.128 | tcp | 2 | 2 | 1637776975.444 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 148.36.167.94 <-> 192.168.0.128 | tcp | 1 | 1 | 1637777303.079 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 241.78.200.130 | tcp | 2 | 2 | 1637777018.399 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 187.154.25.43 <-> 192.168.0.128 | tcp | 1 | 1 | 1637777451.206 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 167.36.46.58 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777154.708 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 249.74.206.241 | tcp | 1 | 1 | 1637777202.594 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 145.70.237.241 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777073.761 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 26.149.226.94 | tcp | 2 | 2 | 1637776972.704 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 38.32.58.226 | tcp | 2 | 2 | 1637777080.864 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 146.76.34.253 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777456.860 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 209.1.81.58 | tcp | 1 | 1 | 1637777228.018 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 107.179.214.121 <-> 192.168.0.128 | tcp | 1 | 1 | 1637777228.919 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 185.167.184.114 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777028.227 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 211.251.166.146 | tcp | 2 | 2 | 1637777288.882 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 49.94.227.121 | tcp | 2 | 2 | 1637777213.650 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 4.71.187.58 | tcp | 2 | 2 | 1637777268.914 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 26.2.231.153 | tcp | 2 | 2 | 1637777462.986 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 247.127.35.27 | tcp | 1 | 1 | 1637777353.638 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 130.23.221.191 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777437.003 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 2.153.21.112 | tcp | 2 | 2 | 1637777463.444 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 118.200.149.145 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777001.083 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 160.153.74.81 <-> 192.168.0.128 | tcp | 2 | 2 | 1637776982.596 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 146.34.70.94 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777171.454 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 124.230.211.254 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777386.554 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 84.246.70.241 | tcp | 2 | 2 | 1637777254.259 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.121.234.11 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777274.255 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 70.238.90.149 | tcp | 2 | 2 | 1637777175.520 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 127.243.174.221 <-> 192.168.0.128 | tcp | 1 | 1 | 1637777031.984 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 147.195.122.229 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777459.237 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 160.239.112.4 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777428.984 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 31.152.144.3 | tcp | 2 | 2 | 1637777128.735 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 10.121.141.148 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777464.621 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 94.90.246.66 | tcp | 2 | 2 | 1637777057.234 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 200.199.207.166 | tcp | 2 | 2 | 1637777190.014 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 253.84.78.99 | tcp | 2 | 2 | 1637777190.693 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 127.186.143.104 <-> 192.168.0.128 | tcp | 1 | 1 | 1637777246.012 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 144.236.68.134 <-> 192.168.0.128 | tcp | 2 | 2 | 1637777287.788 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 56.234.25.254 | tcp | 1 | 1 | 1637776976.678 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 251.79.253.239 | tcp | 2 | 2 | 1637777035.874 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 181.221.170.206 <-> 192.168.0.128 | tcp | 1 | 1 | 1637777042.635 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS TCP SYN Flood Attacks.pcap | 192.168.0.128 <-> 35.33.194.109 | tcp | 2 | 2 | 1637777460.651 | spoofed flood source (attacker MAC -> victim) |  |

### DDoS_UDP

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 197.177.104.239 | udp | 1 | 1 | 1637793134.555 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 242.104.68.153 | udp | 1 | 1 | 1637793069.941 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 242.200.185.120 | udp | 1 | 1 | 1637792943.247 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 89.235.217.75 | udp | 1 | 1 | 1637793178.807 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 204.215.207.12 | udp | 1 | 1 | 1637793127.096 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 36.199.185.199 | udp | 1 | 1 | 1637792918.870 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 168.196.16.252 <-> 192.168.0.128 | udp | 1 | 1 | 1637793018.367 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 115.158.16.244 <-> 192.168.0.128 | udp | 1 | 1 | 1637793027.775 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 214.2.138.167 | udp | 1 | 1 | 1637793019.433 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 18.51.2.97 <-> 192.168.0.128 | udp | 1 | 1 | 1637793217.890 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 66.172.140.9 | udp | 1 | 1 | 1637793024.968 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 149.216.86.199 <-> 192.168.0.128 | udp | 1 | 1 | 1637793199.062 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 115.16.247.165 <-> 192.168.0.128 | udp | 1 | 1 | 1637793096.970 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 16.241.131.199 <-> 192.168.0.128 | udp | 1 | 1 | 1637793046.345 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 165.201.204.54 <-> 192.168.0.128 | udp | 1 | 1 | 1637792996.894 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 7.58.195.244 | udp | 1 | 1 | 1637792927.396 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 119.168.100.103 <-> 192.168.0.128 | udp | 1 | 1 | 1637792958.311 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 12.21.73.46 <-> 192.168.0.128 | udp | 1 | 1 | 1637792892.390 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 201.212.200.47 | udp | 1 | 1 | 1637792942.119 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 102.105.128.47 <-> 192.168.0.128 | udp | 1 | 1 | 1637793035.377 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 154.244.128.24 <-> 192.168.0.128 | udp | 1 | 1 | 1637792860.372 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 5.232.215.35 | udp | 1 | 1 | 1637792996.710 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 85.174.99.66 | udp | 1 | 1 | 1637793116.148 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 207.98.233.35 | udp | 1 | 1 | 1637792939.301 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 165.2.145.145 <-> 192.168.0.128 | udp | 1 | 1 | 1637792872.440 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 211.201.12.168 | udp | 1 | 1 | 1637792950.020 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 165.41.149.138 <-> 192.168.0.128 | udp | 1 | 1 | 1637793216.475 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 57.252.43.75 | udp | 1 | 1 | 1637792889.690 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 91.138.199.250 | udp | 1 | 1 | 1637792857.538 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 104.101.242.21 <-> 192.168.0.128 | udp | 1 | 1 | 1637793157.911 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 134.86.46.210 <-> 192.168.0.128 | udp | 1 | 1 | 1637792893.874 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 80.105.124.236 | udp | 1 | 1 | 1637793178.993 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 16.247.226.125 <-> 192.168.0.128 | udp | 1 | 1 | 1637793169.607 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 177.227.12.87 <-> 192.168.0.128 | udp | 1 | 1 | 1637793198.121 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 102.196.244.173 <-> 192.168.0.128 | udp | 1 | 1 | 1637792927.840 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 80.199.201.21 | udp | 1 | 1 | 1637793101.705 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 200.200.91.46 | udp | 1 | 1 | 1637793206.900 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 214.103.102.38 | udp | 1 | 1 | 1637793065.421 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 146.12.126.240 <-> 192.168.0.128 | udp | 1 | 1 | 1637792885.740 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 128.38.22.89 <-> 192.168.0.128 | udp | 1 | 1 | 1637792855.778 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 48.207.16.140 | udp | 1 | 1 | 1637793195.144 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 198.212.48.82 | udp | 1 | 1 | 1637793078.076 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 193.150.244.117 | udp | 1 | 1 | 1637792964.476 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 36.207.235.102 | udp | 1 | 1 | 1637792842.824 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 158.218.131.75 <-> 192.168.0.128 | udp | 1 | 1 | 1637793073.067 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 27.7.26.226 | udp | 1 | 1 | 1637793010.661 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 38.233.141.110 | udp | 1 | 1 | 1637793128.512 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 22.236.26.134 | udp | 1 | 1 | 1637793060.321 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 245.90.28.215 | udp | 1 | 1 | 1637793026.763 | spoofed flood source (attacker MAC -> victim) |  |
| DDoS UDP Flood Attacks.pcap | 192.168.0.128 <-> 200.87.16.54 | udp | 1 | 1 | 1637793181.926 | spoofed flood source (attacker MAC -> victim) |  |

### MITM

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| MITM (ARP spoofing + DNS) Attack.pcap | d8:f2:ca:8e:17:69 <-> dc:a6:32:fb:69:b5 | arp | 64 | 244 | 1638035454.185 | arp spoofing (attacker MAC claims a foreign IP) |  |
| MITM (ARP spoofing + DNS) Attack.pcap | d8:f2:ca:8e:17:69 <-> ff:ff:ff:ff:ff:ff | arp | 64 | 93 | 1638035527.078 | arp spoofing (attacker MAC claims a foreign IP) |  |

### Normal

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646343.157 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647210.498 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647044.200 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647307.835 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 9 | 9 | 1640646646.352 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646655.885 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 5 | 5 | 1640646481.357 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646000.256 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646430.374 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646951.228 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646394.570 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646641.535 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646213.368 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 9 | 9 | 1640646209.642 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 10 | 10 | 1640646326.848 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646724.463 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646699.318 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646174.225 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640647108.975 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646624.214 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646520.559 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646050.984 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647096.528 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646353.252 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640645995.307 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 4 | 4 | 1640646217.333 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 5 | 5 | 1640647221.397 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647378.357 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647256.271 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646350.213 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646942.729 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647299.560 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646779.440 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 8 | 8 | 1640646517.268 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646476.187 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 10 | 10 | 1640646418.093 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646738.284 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647351.512 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646454.124 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 9 | 9 | 1640646990.189 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646326.338 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640646372.122 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 9 | 9 | 1640646031.686 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646823.928 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640646510.156 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 3 | 3 | 1640647054.884 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646687.678 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 1 | 1 | 1640646550.992 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 6 | 6 | 1640646869.097 | benign capture |  |
| Distance.pcap | 192.168.1.101 <-> 192.168.1.128 | tcp | 2 | 2 | 1640647493.957 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358937.547 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641358743.299 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358291.335 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 5 | 5 | 1641358994.875 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641358316.423 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358628.435 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641358316.749 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 5 | 5 | 1641359095.001 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 1 | 1 | 1641358805.159 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641357791.673 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358973.381 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358245.856 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 6 | 6 | 1641358928.507 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641358033.989 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358831.416 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641357958.941 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641357846.695 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641357964.298 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 1 | 1 | 1641358523.344 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641359077.282 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358696.446 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 8 | 8 | 1641357944.319 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358734.605 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358644.577 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358055.558 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 9 | 9 | 1641358202.171 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 9 | 9 | 1641358149.446 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 1 | 1 | 1641358679.245 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641358662.437 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641358250.406 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 1 | 1 | 1641359094.103 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 9 | 9 | 1641358327.708 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 9 | 9 | 1641357967.468 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641357847.300 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641357805.576 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641358223.006 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 1 | 1 | 1641357902.105 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641358841.304 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641357888.988 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 1 | 1 | 1641359153.618 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641358126.565 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641357979.802 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 5 | 5 | 1641357891.498 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 10 | 10 | 1641358735.275 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 3 | 3 | 1641358812.386 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 1 | 1 | 1641358299.887 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358710.951 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358278.865 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 2 | 2 | 1641358961.046 | benign capture |  |
| Flame_Sensor.pcap | 192.168.7.55 <-> 192.168.7.62 | tcp | 5 | 5 | 1641358943.723 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640655732.805 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640655643.170 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 9 | 9 | 1640656788.979 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640657153.441 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640655651.219 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640656206.791 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640656482.319 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640656468.680 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640657122.968 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640656139.734 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656948.376 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640657391.263 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 9 | 9 | 1640656230.456 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 10 | 10 | 1640656813.769 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 10 | 10 | 1640657200.771 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640657199.488 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640655855.910 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656209.853 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 5 | 5 | 1640655857.164 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640656598.310 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656604.432 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640656450.461 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640655710.593 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 10 | 10 | 1640656919.357 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640657288.248 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 5 | 5 | 1640656789.622 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640655718.707 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640657106.350 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 10 | 10 | 1640657374.544 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640655715.080 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640657218.133 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656826.402 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 10 | 10 | 1640656470.645 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.1 <-> 192.168.3.12 | udp | 8 | 8 | 1640656167.855 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 9 | 9 | 1640655618.473 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640655990.639 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640657363.529 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640657336.635 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 9 | 9 | 1640656575.553 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640655951.976 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640656793.282 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640656022.723 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656610.848 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656535.697 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 10 | 10 | 1640656753.248 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656239.803 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 3 | 3 | 1640655664.912 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656537.503 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 1 | 1 | 1640656874.173 | benign capture |  |
| Heart_Rate.pcap | 192.168.3.12 <-> 192.168.3.18 | tcp | 2 | 2 | 1640656465.630 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641341221.463 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641340709.982 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 10 | 10 | 1641340768.135 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 9 | 9 | 1641340537.186 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641340826.245 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341079.464 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341709.491 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641340193.503 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341147.720 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340486.696 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340612.606 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 9 | 9 | 1641341494.676 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641340424.986 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641341338.758 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 10 | 10 | 1641340268.993 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341098.592 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641341059.787 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 9 | 9 | 1641340909.450 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341542.472 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 9 | 9 | 1641341822.043 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341166.046 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341104.760 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641341734.507 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 10 | 10 | 1641340422.526 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 6 | 6 | 1641341045.493 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641340372.290 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341732.252 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341309.822 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641341782.003 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 4 | 4 | 1641340459.670 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341816.146 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 3 | 3 | 1641340528.608 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 5 | 5 | 1641340985.694 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 3 | 3 | 1641340852.688 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 3 | 3 | 1641340730.467 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 3 | 3 | 1641341211.946 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340283.458 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340311.460 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340323.975 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641340477.600 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641340346.002 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 10 | 10 | 1641340844.994 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 3 | 3 | 1641340824.484 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340937.866 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 10 | 10 | 1641341316.948 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340303.991 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 1 | 1 | 1641341825.084 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641340763.751 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 2 | 2 | 1641341288.705 | benign capture |  |
| IR_Receiver.pcap | 192.168.5.46 <-> 192.168.5.47 | tcp | 3 | 3 | 1641341288.129 | benign capture |  |

### OS_Fingerprinting

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640351.603 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640417.561 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639709.420 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639709.899 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639727.412 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640391.066 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639745.379 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640379.129 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640402.087 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640477.524 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639759.391 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640131.545 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639781.859 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639791.972 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640373.076 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640309.606 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640232.651 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640253.135 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640097.215 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639819.218 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640208.663 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640158.174 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640208.165 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640452.041 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640423.150 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639842.826 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640442.070 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639950.729 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640321.116 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640146.677 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640253.629 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640223.664 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640341.046 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640328.604 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640190.157 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639984.768 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640140.202 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640460.049 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640639999.847 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | icmp | 64 | 664 | 1640639670.940 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640007.766 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640351.106 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640023.762 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640309.111 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640131.054 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640258.128 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640046.375 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640184.185 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640379.616 | attacker <-> victim |  |
| OS Fingerprinting attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1640640063.322 | attacker <-> victim |  |

### Password

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638634894.297 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638641980.318 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638639098.411 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1638646683.804 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638645715.079 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 8 | 8 | 1638645668.674 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638642654.157 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638642310.516 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1638641367.115 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638634694.004 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638642498.541 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638642752.166 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638634049.865 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1638642815.246 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638643556.455 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638633820.977 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638640640.242 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638643866.748 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638639535.870 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638637290.946 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638643739.060 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1638633879.692 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638639968.370 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638634600.310 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638638794.864 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638643922.167 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638644059.018 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638633005.445 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 8 | 8 | 1638636155.331 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638640809.875 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638641432.566 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638641912.462 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638634011.643 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638634680.800 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638636898.348 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638641616.046 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638640340.615 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638634859.871 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638640682.522 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638632982.214 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1638643007.980 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638643585.923 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638643236.892 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638645424.073 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638643442.476 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638645718.453 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1638643657.171 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638639096.003 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638633098.431 | attacker <-> victim |  |
| Password attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638639665.095 | attacker <-> victim |  |

### Port_Scanning

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637774624.356 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637775291.098 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637772486.936 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637770087.799 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637775704.612 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637766351.635 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769472.087 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637770792.598 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637772769.414 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769142.746 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637767776.196 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637768624.188 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637773127.507 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637771365.231 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769831.492 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637772061.199 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637771940.077 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637770284.005 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637773871.509 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637767835.262 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637767256.603 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769451.060 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637767211.553 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637775297.105 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637768435.968 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637766592.895 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637767332.686 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637772021.163 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637775126.865 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637766816.137 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637770667.460 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637766329.610 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637774613.340 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637771405.281 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637768774.397 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769021.605 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637771843.991 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637771249.108 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637770511.255 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769822.482 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637774139.880 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637772472.907 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769826.487 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637770149.861 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769314.986 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637771934.075 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637773886.416 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637769226.833 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637773244.740 | attacker <-> victim |  |
| Port Scanning attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1637773598.020 | attacker <-> victim |  |

### Ransomware

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572594.397 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638573735.150 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569327.693 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569197.542 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572624.809 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569708.250 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569908.545 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572380.891 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638570238.934 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638573725.110 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638571741.001 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638573765.435 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638573704.891 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638568255.850 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638571730.994 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638571140.161 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638568285.981 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569267.622 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572246.559 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572441.615 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572307.159 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569718.265 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569387.774 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569407.817 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572957.973 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569628.135 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638568977.221 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638568877.083 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572675.081 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638570248.949 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569898.530 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638570008.658 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569207.550 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638572350.602 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638568636.717 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572745.851 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572317.298 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 5963 | 1638568123.481 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638570068.730 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569548.020 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638570419.180 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572421.339 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638569037.310 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638571861.168 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638570969.926 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638568766.891 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638573269.225 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638570128.791 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638572877.430 | attacker <-> victim |  |
| Ransomware attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638573694.883 | attacker <-> victim |  |

### SQL_injection

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218150.708 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638218143.246 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218565.934 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638218595.609 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638218208.280 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638218228.902 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638218240.049 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218209.194 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218577.475 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218251.533 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638218516.210 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218122.828 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218453.133 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638218201.536 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638218121.541 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638218159.903 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638218595.484 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638218264.654 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218255.959 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218512.577 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218529.380 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218143.595 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638218343.276 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638218419.283 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638218534.381 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218481.468 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218280.645 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218472.595 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638218614.902 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638218565.931 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218329.071 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218418.894 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638218200.371 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218269.375 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638218459.318 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218601.399 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 7 | 7 | 1638218449.623 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638218339.274 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218145.581 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638218330.941 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218281.038 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218201.750 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218434.533 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638218438.811 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218252.405 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638218256.272 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638218120.097 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638218459.721 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638218451.265 | attacker <-> victim |  |
| SQL injection attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638218294.589 | attacker <-> victim |  |

### Uploading

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828701.083 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828718.473 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638829006.738 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 8 | 8 | 1638828662.519 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638828722.483 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638828800.626 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638828965.781 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828952.825 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638828961.075 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638828966.049 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 8 | 8 | 1638828769.349 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828579.198 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828706.059 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638828800.150 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828705.091 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828707.973 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828572.978 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828716.622 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638828833.624 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638828800.250 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828951.222 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828531.754 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638828961.385 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828840.550 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828709.692 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828531.748 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828706.253 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828840.656 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638828737.906 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828721.579 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638828723.097 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828699.023 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828715.662 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638828731.108 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828961.486 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828715.808 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 8 | 8 | 1638828715.935 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638828708.156 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828951.604 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828713.857 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638829006.008 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638828707.393 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828723.049 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 8 | 8 | 1638828631.633 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828579.277 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828567.522 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828769.770 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828707.894 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638828707.961 | attacker <-> victim |  |
| Uploading attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638828723.328 | attacker <-> victim |  |

### Vulnerability_scanner

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638817250.326 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815980.136 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638814982.017 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 162 | 1638815451.100 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815125.582 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638816670.166 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815418.184 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638816609.984 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638816660.378 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815124.519 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 215 | 1638815903.897 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638815826.824 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815738.779 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638815017.439 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815418.168 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 2 | 2 | 1638816121.925 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638815380.497 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 18 | 18 | 1638816856.137 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638816481.683 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815169.301 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 216 | 1638815006.126 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 215 | 1638816474.511 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638814990.437 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638817112.388 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638814946.702 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638816888.546 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638815125.513 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638817160.865 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 31 | 31 | 1638815640.756 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638815702.701 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638815418.134 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638815849.450 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638814950.324 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638815643.646 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638816482.953 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638816278.330 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638814981.949 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638817136.693 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638817158.437 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638816670.128 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638816260.397 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638816121.630 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638815129.529 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638815467.406 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638816657.319 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638816306.781 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638817239.907 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638817160.928 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638814942.544 | attacker <-> victim |  |
| Vulnerability scanner attack.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 64 | 215 | 1638815643.653 | attacker <-> victim |  |

### XSS

| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |
|---|---|---|---:|---:|---:|---|---|
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638209436.469 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638208361.705 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638211187.084 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638207679.417 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638208434.315 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638210822.644 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638208544.912 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638211150.854 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638210446.100 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638209431.392 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 4 | 4 | 1638211359.974 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638208054.058 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638209914.042 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638210187.721 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638205805.502 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638204318.034 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638210415.098 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638210328.847 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638204503.581 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638210018.263 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638209877.870 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638205773.650 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638208465.845 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638211911.531 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638205573.960 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638208984.101 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638211406.529 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638207365.368 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 9 | 9 | 1638207495.283 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638207743.915 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638206696.164 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638209459.774 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 8 | 8 | 1638211388.301 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638205079.733 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638205180.094 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638209922.013 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638210090.764 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638207890.757 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638208884.680 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638206107.496 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638209295.908 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638207015.700 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638211504.946 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 5 | 5 | 1638204632.738 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 3 | 3 | 1638211698.465 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 10 | 10 | 1638208205.519 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638205969.669 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638210132.617 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 1 | 1 | 1638208727.076 | attacker <-> victim |  |
| XSS attacks.pcap | 192.168.0.128 <-> 192.168.0.170 | tcp | 6 | 6 | 1638205904.610 | attacker <-> victim |  |

## Sign-off

- [ ] counts match the official CSV within expectation (explain any gap)
- [ ] the sample per class inspected, mislabels noted above
- [ ] dropped fractions and the reasons table are explained
- [ ] the classes left out and the label-noise table are acceptable

Reviewed by: ____  Date: ____