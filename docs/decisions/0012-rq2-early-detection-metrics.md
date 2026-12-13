# ADR 0012 — RQ2 early-detection metrics, the five-packet cut, and tau chosen on validation only

**Status:** accepted, 13 Dec 2026. Builds on ADR 0003 (halting head) and ADR 0008 (evaluation protocol).
Code: `spiky/eval/early_detection.py`, `scripts/eval/early_detection.py`, `tests/test_early_detection.py`.

**Context.** RQ2 asks whether the streaming student detects an attack after the first few packets of a flow,
and at what cost in false alarms. The harness (`spiky.metrics.halting.halting_sweep`) already gives, per
tau, the macro-F1 at the first halt, the mean packets read and the fraction of flows "alerted before the
end". Those numbers do not answer RQ2:

1. They score the first *halt*, whatever its class. A Normal flow that halts at packet 1 as Normal counts as
   "alerted at packet 1". On Edge-IIoTset two thirds of the test flows are Normal, so the "mean packets to
   alert" (1.71 for the Stage 1 student at tau = 0.9) and the "fraction alerted before the end" (90.2%)
   mostly describe how fast benign flows are cleared, not how fast attacks are caught.
2. They have no false-alarm rate, so tau cannot be set as an operator would set it.
3. Attack flows are short: DDoS, scans, backdoor and ransomware flows have a median of 2 stored packets;
   password and SQL injection 5; XSS and the vulnerability scanner 6; Normal 9. A 2-packet flow cannot be
   detected at packet 4, so absolute packet counts mix earliness with flow length.
4. tau had been fixed at 0.9 by hand. Any value read off a test curve would be tuned on test.

**Decision.**

1. *Events.* After packet t (0-based) of a flow with stored length L the model gives `pred[t]` (argmax) and
   `p_halt[t]`. It *halts* at t when `p_halt[t] > tau` (strict, as the harness). It raises an *attack alarm* at
   t when it halts there with an attack class (`pred[t] != Normal`). Padding past L is never read.
2. *Monitor policy (headline).* The device reads every packet and alerts at the first attack alarm. A benign
   halt does not stop it. This is the stricter policy for false alarms, because every packet of a benign flow
   can raise one. For an attack class, per group of flows:
   * *detected*: the flow has an alarm (binary detection, any attack class);
   * *correct class*: the first alarm's class is the true class;
   * *packets to alert* = index of the first alarm + 1, over detected flows (mean, median, p90; median and p90
     by the inverted CDF, so they are packet counts);
   * *fraction of length* = packets to alert / L, over detected flows;
   * *early*: detected strictly before the last stored packet, over all flows of the group;
   * the end-of-flow classifier (`pred[L-1]`, no tau) as reference.
   For Normal flows: *false-alarm rate* = flows with an alarm at any packet / Normal flows (also weighted by the
   shards' natural-proportion `weight`, ADR 0007/0008); *per-packet false-alarm rate* = alarmed packets of
   Normal flows / all packets of Normal flows.
3. *Decide-once policy (comparison).* The first halt of any class is final; a flow that never halts is decided
   at its last packet. This is what `halting_sweep` scores, and the module reproduces it exactly (pinned by a
   test). It is reported next to the monitor policy, with its macro-F1, packets read, detection and false-alarm
   rates.
4. *Groups.* Every fine attack class (all flows, and flows with L >= 5), pooled and macro-averaged over attack
   classes (macro = unweighted mean over the classes with flows in the group), and the stored-length buckets
   1-2, 3-4, 5-8, 9-16, 17+. Packet counts use the stored length (at most 64), the part of the flow the
   model reads; 202 test flows are longer than 64 packets, 193 of them vulnerability-scanner flows.
5. *The five-packet cut.* The headline early-detection table uses flows with L >= 5. A flow of that length
   can be detected inside its first four packets and still strictly before its end, and F1 after k packets
   (0.547, 0.626, 0.787, 0.800 for k = 1, 2, 4, 8) shows that the first four packets are where the decision
   forms. A cut at 4 would admit flows whose only "early" outcome is an alert in the first three packets; the
   cut also matches a bucket edge, so the long-flow groups are unions of whole strata. The price is coverage:
   on Edge-IIoTset only DDoS HTTP, the vulnerability scanner, SQL injection, XSS, uploading and password have
   long flows; DDoS UDP / ICMP / TCP, port scanning, OS fingerprinting, backdoor and ransomware have none.
   The all-flows table and the length buckets are therefore always reported next to it.
6. *tau on validation only.* The grid is 0, 0.3, 0.4, 0.5, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.98,
   0.99, 0.995, 0.999. tau = 0 makes every packet count: it alerts on the first attack-class prediction and does
   not use the halting head, so it is the reference the head is measured against. A tau is *admissible* for a
   budget (0.1%, 1%, 5%) when the *validation* Normal-flow false-alarm rate at it is within the budget. Two rules
   pick among the admissible taus:
   * `far<b>_class` (the headline, budget 1%): the highest validation macro correct-class alert rate over all
     flows; ties go to the smaller tau;
   * `far<b>` (binary detection): the smallest admissible tau. Detection and false alarms both fall as tau
     rises, so this is the most sensitive and earliest tau the budget allows.
   If no tau meets a budget, the tau with the lowest validation false-alarm rate is taken and flagged. The tau
   maximising the validation decide-once macro-F1 is reported as a third rule. Test is read once at each
   selected tau. Curves over tau are drawn on test only as curves, labelled as such, and never pick anything.

   The binary rule alone was the first design. On the Stage 1 validation outputs it proved degenerate: Normal
   flows almost never raise an attack alarm at any tau (validation false-alarm rate about 0.01% from tau = 0
   on), so every budget admits the whole grid and the binary rule returns its lowest tau. There the first
   alarm comes at packet 1 and names the wrong attack class for about half the classes. The halting head
   earns its keep on *which* attack it is, not on *whether* there is one, so the headline rule optimises the
   class. The change was motivated by the validation sweep. The same exploratory printout also showed the
   student's test sweep, so the rule's design was not blind to test; but it contains no test quantity, and
   every tau it picks is chosen from validation alone.
7. *Uncertainty.* Percentile bootstrap 95% CIs over flows, 1,000 replicates, seed 0, stratified by (class,
   length bucket) so every stratum keeps its size (the splits are capped per class by design, ADR 0007). One
   set of resamples per split is shared by every tau, group and model, so two models' numbers are paired.
   Class counts are printed with every table. Inside one class the stratified bootstrap is a binomial
   resample, so its interval collapses to a point when every flow (or none) succeeds; per-class detected,
   correct-class and early rates and the false-alarm count therefore carry exact (Clopper-Pearson) 95%
   intervals instead (13 of 13 gives [75.3%, 100%], not [100%, 100%]). Macro averages keep the bootstrap
   interval and inherit that optimism from their small classes.

**Consequences.**

* A zero false-alarm count gives a degenerate bootstrap interval ([0, 0]); the exact interval for 0 of
  50,000 Normal flows reaches about 0.007%.

* "Packets to alert" in the RQ2 tables means packets until the first *attack* alarm. The harness's "mean
  packets to alert" and "fraction alerted before the end" keep their meaning (first halt of any class) and are
  only used to check that the checkpoints reproduce; reports must not quote them as attack-detection latency.
* The headline early-detection numbers cover the six attack classes with long flows. The short-flow classes
  are reported in the all-flows table, where "early" can only mean an alert at the first of two packets.
* Every model, including later students (Stage 2, Stage 3), is scored by the same script on any run
  directory; the operating point of each is re-selected on its own validation outputs.
* XGBoost on prefixes is not scored: it is not a streaming model, its `p_halt` is a class-probability margin
  rather than a trained halting head, and its decision at a flow's last packet comes from the full-flow
  booster, which knows that the flow has closed.
