// Builds docs/Spiky_Project_Report_Edge-IIoTset.docx (the project report).
//   cd docs/report && npm install && node build_report.js [out.docx]
// Then open the .docx in Word and update the table of contents (right-click it, Update Field, Update entire table).
// All text and numbers are in this file; the S2 block near the top holds the Stage 2 values. Sources of the numbers:
// docs/reports/results_edge_iiotset_tables.md (test results of every model) and
// docs/reports/rq2_early_detection_stage{1,2}*.md (early detection). See docs/report/README.md.
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, LevelFormat, BorderStyle, PageBreak, TableOfContents, Footer, PageNumber, ImageRun,
} = require("docx");

const NAVY = "101A3A", ACCENT = "3B5BDB", GREY = "5B6475", LIGHT = "EEF1FA";
const FONT = "Arial";

const R = (text, run = {}) => new TextRun({ text, font: FONT, size: 22, ...run });
const B = (text) => R(text, { bold: true });
const C = (text) => new TextRun({ text, font: "Consolas", size: 20, color: "243B7A" });
const P = (content) => new Paragraph({
  spacing: { after: 120, line: 276 },
  children: Array.isArray(content) ? content : [R(content)],
});
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const bullet = (runs) => new Paragraph({
  numbering: { reference: "bullets", level: 0 }, spacing: { after: 60, line: 276 },
  children: Array.isArray(runs) ? runs : [R(runs)],
});

function table(header, rows, widths) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (content, w, isHeader, shade) => new TableCell({
    width: { size: w, type: WidthType.DXA },
    shading: isHeader ? { type: ShadingType.CLEAR, fill: NAVY, color: "auto" }
      : (shade ? { type: ShadingType.CLEAR, fill: LIGHT, color: "auto" } : undefined),
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({
      spacing: { after: 0, line: 252 },
      children: (Array.isArray(content) ? content : [content]).map(c =>
        typeof c === "string"
          ? new TextRun({ text: c, font: FONT, size: 19, bold: isHeader, color: isHeader ? "FFFFFF" : "000000" })
          : c),
    })],
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [
      new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, widths[i], true, false)) }),
      ...rows.map((r, ri) => new TableRow({ children: r.map((c, i) => cell(c, widths[i], false, ri % 2 === 1)) })),
    ],
  });
}
const spacer = () => new Paragraph({ spacing: { after: 120 }, children: [] });
const code = (lines) => lines.map(l => new Paragraph({
  spacing: { after: 0, line: 240 }, shading: { type: ShadingType.CLEAR, fill: "F4F6FB", color: "auto" },
  indent: { left: 200 }, children: [new TextRun({ text: l, font: "Consolas", size: 18 })],
}));
const pageBreak = () => new Paragraph({ children: [new PageBreak()] });

const path = require("path");
const FIG = path.join(__dirname, "figures", "tradeoff_stage1.png");
// ================================================================ Formal project report, Edge-IIoTset
// Stage 2 values: fill these when the final runs arrive; null prints as a yellow [pending] cell.
const S2 = {
  sm: { val: "0.829", test: "0.805", w: "0.796", f1: "0.557", f4: "0.791", f8: "0.805", halt: "0.798", pk: "1.6", spike: "0.230", gate: "pass" },
  ns: { val: "0.819", test: "0.810", w: "0.810", f1: "0.557", f4: "0.795", f8: "0.810", halt: "0.817", pk: "1.7", spike: "0.228", gate: "pass" },
  sm_pc: { http: "0.78", vuln: "0.87", sqli: "0.71", xss: "0.92", upl: "0.89", back: "0.00", rans: "0.09" },
  ns_pc: { http: "0.82", vuln: "0.96", sqli: "0.75", xss: "0.96", upl: "0.87", back: "0.00", rans: "0.00" },
  rq2_sm: { tau: "0.95", far: "0 / 50,000", det: "73.9% [73.5, 74.2]", cor: "72.2% [71.8, 72.6]", pta: "2.22", cor5: "93.3% [92.4, 94.2]", pta5: "3.34" },
  rq2_ns: { tau: "0.70", far: "4 / 50,000", det: "99.7% [99.6, 99.8]", cor: "73.7% [73.2, 74.1]", pta: "1.57", cor5: "85.9% [84.8, 87.0]", pta5: "2.60" },
  abstract: "With the plan's preset loss weights it leaves the end-of-flow score almost unchanged (test macro-F1 0.805) but moves the student's streaming behaviour towards the teacher's: on flows of five or more packets it now names the correct attack on 93.3% (teacher 95.2%), mainly by waiting past the opening packets that XSS shares with other attacks, at the cost of later alerts and missed short attack flows.",     // one sentence on the Stage 2 result for the abstract
  reading: [
    "Distillation with the preset weights changes the end-of-flow score little (Table 4). The selective student's best validation macro-F1 is 0.829 (epoch 10 of 20), the same as after Stage 1, and its test macro-F1 rises from 0.800 to 0.805; the non-selective control goes from 0.800 to 0.810. Both changes are within what one seed can resolve. Spike rates rise from 0.18 to 0.23, still inside the gate. Per class (Table 12), the control gains on SQL injection (0.60 to 0.75) and uploading (0.66 to 0.87) and loses backdoor (0.35 to 0.00); the selective student changes by at most 0.05 on any class.",
    "The streaming behaviour changes more (Table 13). Validation now selects a high threshold for the selective student (τ = 0.95). On flows of five or more packets it names the correct attack on 93.3% [92.4, 94.2], 3.5 points [2.7, 4.3] more than after Stage 1 and 1.9 points [1.0, 2.7] behind the teacher, against 5.4 points after Stage 1. The gain comes mainly from XSS, whose correct-alert rate on long flows rises from 61.7% to 82.0%: the student has learned to wait past the opening packets XSS shares with other attacks, as the teacher does. The price is later alerts (3.34 packets on long flows, half the flow, against 2.82) and fewer alerts on short flows: at this threshold it detects 73.9% of all attack flows, against 99.1% after Stage 1 and 81.2% for the teacher, and it never alerts on backdoor or ransomware.",
    "The non-selective control moves the other way. Validation selects τ = 0.70; it detects 99.7% of attack flows and alerts after 2.60 packets on long flows, but names the correct class on only 85.9% of long flows, 7.4 points [6.4, 8.3] fewer than the selective student. Four of its 50,000 benign test flows raised an alarm.",
  ],      // paragraphs (array of strings) for Section 6.6
  discussion: "Distillation did what it was meant to do for early detection: it moved the student's streaming behaviour towards the teacher's, closing most of the long-flow gap (from 5.4 to 1.9 points) and largely repairing the XSS failure, without changing the end-of-flow score. The cost is a more conservative operating point that loses short attack flows. The preset weights were not tuned; whether tuned weights keep the long-flow gain without that cost is the first question for the completed search (Section 6.5).",   // one paragraph for Section 7.3
  conclusion: "Distilling the teacher (Stage 2, preset weights) leaves the end-of-flow score unchanged but brings the student's long-flow early detection to within 1.9 points of the teacher (93.3% correct), at the cost of later alerts and missed short attack flows.",   // one sentence for the conclusion
};
const v = (x) => (x === null || x === undefined ? "PENDING" : x);
const PEND = "FFF2B3";
const PR = (text) => new TextRun({ text, font: FONT, size: 22, italics: true, color: "7A5C00",
  shading: { type: ShadingType.CLEAR, fill: PEND, color: "auto" } });
const orPending = (x, label) => (x ? R(x) : PR(`[pending: ${label}]`));

function tbl(header, rows, widths, size = 19) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (content, w, isHeader, shade) => {
    const pending = content === "PENDING";
    const fill = isHeader ? NAVY : (pending ? PEND : (shade ? LIGHT : null));
    return new TableCell({
      width: { size: w, type: WidthType.DXA },
      shading: fill ? { type: ShadingType.CLEAR, fill, color: "auto" } : undefined,
      margins: { top: 50, bottom: 50, left: 80, right: 80 },
      children: [new Paragraph({ spacing: { after: 0, line: 240 },
        children: (Array.isArray(content) ? content : [content]).map(c => typeof c === "string"
          ? new TextRun({ text: pending ? "[pending]" : c, font: FONT, size, bold: isHeader, italics: pending,
              color: isHeader ? "FFFFFF" : (pending ? "7A5C00" : "000000") })
          : c) })],
    });
  };
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [
      new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, widths[i], true, false)) }),
      ...rows.map((r, ri) => new TableRow({ cantSplit: true,
        children: r.map((c, i) => cell(c, widths[i], false, ri % 2 === 1)) })),
    ],
  });
}
let tableNo = 0, figNo = 0;
const caption = (text) => { tableNo += 1; return new Paragraph({ spacing: { before: 160, after: 80 }, keepNext: true,
  children: [new TextRun({ text: `Table ${tableNo}. `, font: FONT, size: 19, bold: true, color: NAVY }),
             new TextRun({ text, font: FONT, size: 19, color: GREY })] }); };
const note = (text) => new Paragraph({ spacing: { before: 60, after: 160, line: 252 },
  children: [new TextRun({ text, font: FONT, size: 18, color: GREY, italics: true })] });
const eq = (text, no) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 100, after: 140 },
  children: [new TextRun({ text, font: "Cambria Math", size: 22, italics: true }),
             ...(no ? [new TextRun({ text: `      (${no})`, font: FONT, size: 20, color: GREY })] : [])] });
const pendingBox = (text) => new Paragraph({
  spacing: { before: 120, after: 160, line: 264 }, keepNext: true,
  shading: { type: ShadingType.CLEAR, fill: PEND, color: "auto" },
  border: { left: { style: BorderStyle.SINGLE, size: 18, color: "C9A400", space: 8 } }, indent: { left: 120 },
  children: [new TextRun({ text: "To be completed: ", font: FONT, size: 21, bold: true, color: "7A5C00" }),
             new TextRun({ text, font: FONT, size: 21, color: "5A4500" })] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun({ text: t, font: FONT })] });

const children = [];

// ---------------------------------------------------------------- title page
children.push(new Paragraph({ spacing: { before: 1700, after: 200 }, alignment: AlignmentType.CENTER,
  children: [new TextRun({ text: "Spiking Mamba for Streaming Network Intrusion Detection", font: FONT, size: 46, bold: true, color: NAVY })] }));
children.push(new Paragraph({ spacing: { after: 700 }, alignment: AlignmentType.CENTER,
  children: [new TextRun({ text: "Project report: design, training and early-detection evaluation on Edge-IIoTset", font: FONT, size: 26, color: GREY })] }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
  children: [new TextRun({ text: "Ahmad Ali", font: FONT, size: 26, bold: true })] }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [R("13 December 2026")] }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 900 },
  children: [R("Code: "), C("github.com/ahmadali507/Spiky"), R(" (main branch)")] }));
children.push(pageBreak());

// ---------------------------------------------------------------- abstract + contents
children.push(new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: "Abstract", font: FONT, size: 32, bold: true, color: NAVY })] }));
children.push(P("Network intrusion detection on Internet-of-Things edge devices must decide on a connection while its packets are still arriving, and within a small energy budget. Most learned detectors classify a flow only after it has ended. This project builds a streaming detector that reads a flow one packet at a time: a selective state-space model in the style of Mamba that computes with spikes, emits a class after every packet, and carries a halting head that decides when the current answer can be trusted. Its state update is a multiplier-free shift-leak recurrence whose leak is chosen per packet from the input, so the selectivity of Mamba is kept in a form suited to integer, event-driven hardware."));
children.push(P("On Edge-IIoTset (283,101 flows, 14 classes, time-blocked splits) we train the spiking student, a non-selective spiking control of the same size, a full-precision Mamba teacher and five conventional baselines under one protocol. After two defects in the spiking block were found and fixed, the spiking student reaches a test macro-F1 of 0.800 (teacher 0.874, best baseline 0.890) while its spiking layers fire on 18% of steps. In a streaming evaluation with the alert threshold chosen on validation only, the student flags 99.1% of attack flows as attacks and names the correct attack on 77.3% of them, 89.8% on flows of five or more packets, where it alerts after 2.8 packets on average (41% of the flow); it raised one false alarm in 50,000 benign test flows. The selective student and its non-selective control tie on the end-of-flow score; in streaming detection they differ, but the direction depends on the training stage and on the threshold chosen, so a single seed does not settle whether selectivity survives spiking."));
children.push(new Paragraph({ spacing: { after: 120, line: 276 }, children: [
  R("A second training stage distils the teacher into the student. "),
  orPending(S2.abstract, "Stage 2 result")] }));
children.push(spacer());
children.push(new Paragraph({ spacing: { after: 120 }, children: [new TextRun({ text: "Contents", font: FONT, size: 28, bold: true, color: NAVY })] }));
children.push(new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" }));
children.push(pageBreak());

// ---------------------------------------------------------------- 1 introduction
children.push(H1("1. Introduction"));
children.push(P("Industrial and consumer IoT deployments put large numbers of weakly protected devices on networks that are monitored, if at all, at the edge: on gateways, switches and small embedded computers. A network intrusion detection system (NIDS) at that point faces two constraints that most published detectors ignore. It has to decide early, because an attack that is recognised only after its flow has closed has already done its work; and it has to be cheap, because the device that runs it has a few watts and no accelerator."));
children.push(P("Learned NIDS models are usually evaluated on flow-level feature tables computed after a connection ends, which makes them post-hoc classifiers. Sequence models that read raw packets can in principle decide earlier, and selective state-space models such as Mamba [1] are attractive for this setting: they process a sequence in linear time with a constant-size state, and their input-dependent dynamics let them keep or forget information packet by packet. Spiking neural networks [5] offer the complementary property of event-driven, mostly multiplication-free computation whose cost scales with activity. Whether the two can be combined without losing the selectivity that makes Mamba effective has not been tested on streaming network traffic."));
children.push(P("This project asks whether a Mamba block can stay selective while computing with spikes, and whether that selectivity helps to classify packet streams early. It contributes:"));
children.push(bullet([B("A selectivity-preserving spiking Mamba block "), R("whose state follows a shift-leak recurrence u ← u − (u ≫ k) + Δ·B·s with a per-packet shift k chosen from the input, giving leaks between 0.5 and 0.996 without multipliers (Section 4).")]));
children.push(bullet([B("A streaming detector with a learned halting head "), R("trained to predict that the current answer is correct and will stay correct, so the alert time is chosen by the model and a single threshold (Section 4.6).")]));
children.push(bullet([B("A leakage-aware packet-level pipeline for Edge-IIoTset "), R("with masking of identifying fields, de-duplication and time-blocked splits, and one evaluation protocol shared by eight models (Section 5).")]));
children.push(bullet([B("An early-detection evaluation "), R("that measures time to detect, correct-class alerts and benign false alarms per attack class and flow length, with the operating threshold chosen on validation only (Section 6.4).")]));
children.push(bullet([B("Two training defects of spiking state-space blocks and their fixes "), R("(Section 6.3): a train/evaluation mismatch caused by normalisation inside the recurrent loop, and an exploding gradient in the step-size parameterisation.")]));
children.push(P("Section 2 reviews related work, Section 3 states the problem and research questions, Section 4 describes the models and their training, Section 5 the experimental setup, Section 6 the results, Section 7 discusses them, Section 8 lists limitations and Section 9 concludes."));

// ---------------------------------------------------------------- 2 related work
children.push(H1("2. Background and related work"));
children.push(H2("2.1 Learned intrusion detection and early decisions"));
children.push(P("Learned intrusion detectors range from gradient-boosted trees on flow statistics [7] to convolutional, recurrent and attention-based models on packet sequences [8, 22]. Benchmarks are usually reported at the flow level, after the flow has ended. Early classification, deciding from a prefix of the flow, has been approached by training on fixed first-k-packet windows or by stopping rules on a classifier's confidence. Adaptive computation time [6] learns when to stop in recurrent models through a ponder cost; we instead train a halting head on an explicit target (Section 4.6) and choose its threshold on validation data."));
children.push(H2("2.2 State-space models and Mamba"));
children.push(P("Structured state-space models (S4 [2]) describe a sequence layer by a linear recurrence hₜ = Ā hₜ₋₁ + B̄ xₜ, yₜ = C hₜ, with parameters fixed over time. Mamba [1] makes the step size Δ and the matrices B and C functions of the input, so the model chooses at each step how much to remember. This selectivity is what lets Mamba ignore irrelevant tokens and keep long-range information, and it is the property whose survival under spiking this project tests."));
children.push(H2("2.3 Spiking neural networks"));
children.push(P("Spiking networks communicate with binary events. Leaky integrate-and-fire (LIF) neurons accumulate input in a membrane potential and emit a spike when it crosses a threshold; the non-differentiable spike is trained with surrogate gradients [5]. On neuromorphic or integer hardware the products of weights with binary spikes become additions, which is the basis of the energy argument for spiking models [10]. Their accuracy is typically below that of conventional networks, and training them reliably is a research problem in itself."));
children.push(H2("2.4 Spiking state-space models"));
children.push(P("Several recent works combine spikes with state-space layers. SpikingSSMs [13] and SPikE-SSM [14] build spiking versions of non-selective (time-invariant) SSMs. SpikeMamba [11] rewrites a Mamba module in the spike domain for biosignal classification, and SpikingMamba [12] distils a Mamba language model into a spiking student with output distillation and hidden-state alignment on three layers. Spiking front ends for Mamba have been proposed for event-based vision [17]. NeuronSpark [15] introduces a spiking neuron with input-dependent decay, the closest mechanism to ours, for language modelling. Fixed-point diagonal SSMs have been run on Loihi 2 [16]. None of these targets intrusion detection, streams packets with a per-packet early exit, or tests whether selectivity survives spiking against a matched non-selective control."));
children.push(H2("2.5 Gap addressed"));
children.push(P("The gap is the combination: a spiking, selective state-space model that reads packets as they arrive, decides when to alert, and is evaluated for early detection against both a non-selective spiking control and full-precision models under one protocol."));

// ---------------------------------------------------------------- 3 problem
children.push(H1("3. Problem formulation and research questions"));
children.push(P("A flow is a sequence of packets x₁, …, x_L between two endpoints (L ≤ 64 stored packets). A streaming detector reads one packet at a time and after packet t emits class probabilities pₜ over C classes (Normal and the attack classes) and a halting probability qₜ. Given a threshold τ, it raises an alert at the first packet t with qₜ > τ and an attack class as its prediction. The goals are a correct class at the end of the flow, a correct alert as early as possible, and few alerts on benign flows."));
children.push(caption("Research questions of the project."));
children.push(tbl(["RQ", "Question", "Evidence", "Status in this report"], [
  ["RQ1", "Does selectivity survive spiking?", "Selective spiking student vs a non-selective spiking control of the same size and code vs the full-precision teacher", "Evidence with one seed; not settled (Section 7.1)"],
  ["RQ2", "How early can it decide?", "Macro-F1 after k packets; alert time, correct-class alerts and false alarms per class and flow length; threshold chosen on validation", "Answered for both training stages (Sections 6.4, 6.6)"],
  ["RQ3", "What do sparsity and halting save?", "Spike rates, synaptic operations, energy per flow, latency on a Raspberry Pi", "Spike rates only (Section 6.1); rest future work"],
  ["RQ4", "Does it generalise?", "Leave-one-family-out zero-day detection; cross-dataset transfer", "Future work"],
], [700, 2400, 3700, 2500], 18));

// ---------------------------------------------------------------- 4 method
children.push(H1("4. Method"));
children.push(H2("4.1 Overview"));
children.push(P("All sequence models share the same per-packet input and the same per-packet outputs: class logits and a halting probability after every packet. The full-precision Mamba teacher is trained first. The spiking student is trained in two stages: Stage 1 trains it on the labels alone, Stage 2 continues from the Stage 1 weights with distillation from the frozen teacher. The non-selective control is the same code with selectivity switched off and is trained identically."));
children.push(H2("4.2 Per-packet input"));
children.push(P("Each packet becomes 19 header features and 64 masked bytes. The header features are packet length, log inter-arrival time, direction, IP header length, TTL, a one-hot protocol (TCP, UDP, ICMP, ARP, other), TCP window, six TCP flags, payload length and a destination-port class (a service bucket, not the port number). The bytes are the first 64 bytes from the start of the IP (or ARP) header with addresses, identifiers, sequence numbers and checksums set to zero, so the models cannot recognise lab hosts. TTL and TCP window are given relative to the first packet of the same direction in the flow: a host's own level cancels and only changes inside the flow remain, which removes an operating-system shortcut while keeping real signal (ADR 0008)."));
children.push(H2("4.3 Full-precision Mamba teacher"));
children.push(P("The teacher is a pure-PyTorch selective SSM with four layers, model width 64, inner width 128 (expansion 2), state size 16, a causal depthwise convolution of width 4 and S4D-real initialisation; it has 169,295 parameters. For each layer, channel and state it computes"));
children.push(eq("hₜ = exp(Δₜ A) ⊙ hₜ₋₁ + Δₜ Bₜ xₜ,    yₜ = Cₜ · hₜ + D xₜ", 1));
children.push(P("with Δₜ = softplus(·), Bₜ and Cₜ computed from the input. Its step function gives the same outputs as its sequence function to 1e-5, so it can run one packet at a time."));
children.push(H2("4.4 Selective spiking student"));
children.push(P([B("Spike encoder. "), R("The first packet's header features are thermometer-coded into four level spikes each, so absolute values are visible. For later packets each feature emits a signed delta spike when it changes by more than a learned per-feature threshold, and an arrival spike marks every packet so that repetition stays visible (a flood of identical packets is not silence). Binary fields and the eight bit-planes of the 64 bytes are spikes already. The encoder produces 563 ternary channels; a quiet connection produces almost no spikes.")]));
children.push(P([B("Spike-driven projections. "), R("The input projection and the causal convolution receive spikes, so their products with weights reduce to sums of selected weight columns. LIF neurons with soft reset and an arctangent surrogate gradient re-spike after the convolution.")]));
children.push(P([B("Selectivity. "), R("Δₜ, Bₜ and Cₜ are computed from the convolution's spikes as in the teacher. The step size passes through a softplus and is bounded (ADR 0011, Section 6.3).")]));
children.push(P([B("Shift-leak recurrence. "), R("The student keeps a state u of exactly the teacher's shape (inner width × state size per layer) and updates it without multipliers:")]));
children.push(eq("uₜ = uₜ₋₁ − (uₜ₋₁ ≫ kₜ) + Δₜ Bₜ ⊙ sₜ,    kₜ = clamp(round(−log₂(1 − exp(Δₜ A))), 1, 8)", 2));
children.push(P("The effective leak is βₜ = 1 − 2^(−kₜ) ∈ {0.5, 0.75, …, 0.996}, a memory of about 2 to 256 packets chosen per packet from the input. The naive form u ≫ k would give leaks of at most 0.5 and forget everything within a few packets. The rounding is trained with a straight-through estimator, and an integer variant of the scan reproduces the floating-point path (unit-tested)."));
children.push(P([B("Output and gate. "), R("The readout yₜ = Cₜ · uₜ + D sₜ feeds an output LIF neuron; the threshold and reset act on the output, not on the state, so u stays a faithful selective state and can be aligned with the teacher's. A spiking gate branch masks the output before the output projection.")]));
children.push(P([B("Normalisation. "), R("Batch normalisation [21] statistics are pooled over the real (unpadded) packets of the whole sequence, and the block runs over the sequence in phases, so training and evaluation compute the same function (ADR 0010, Section 6.3).")]));
children.push(P("The student has 172,841 parameters, about 2% more than the teacher."));
children.push(H2("4.5 Non-selective spiking control"));
children.push(P("The RQ1 control uses the same code, initialisation and training with selectivity switched off: Δ, B and C are learned parameters that do not depend on the input. It has 168,745 parameters. Any difference between the two spiking models is therefore due to input-dependent dynamics alone."));
children.push(H2("4.6 Readout and halting head"));
children.push(P("After each packet a linear classifier gives class logits. A halting head reads a detached copy of the logits, their margin and the packet index and outputs qₜ. Its target is 1 when the current prediction is correct and remains correct for the rest of the flow (a reverse cumulative product of per-packet correctness), and it is trained with binary cross-entropy. At test time τ is a single threshold, chosen on validation data (Section 5.5)."));
children.push(H2("4.7 Training"));
children.push(P("All neural models minimise a per-packet cross-entropy with mild growth of the weight over packet position (later packets count slightly more) and class weights proportional to inverse class frequency to the power 0.5, plus λ_halt = 0.1 times the halting loss. Optimisation uses AdamW [18] with weight decay 0.01, a one-cycle learning-rate schedule [19] with peak 2·10⁻³, batch size 256, gradient clipping at 1.0 and 20 epochs; the checkpoint with the best validation macro-F1 is kept."));
children.push(P([B("Stage 1 "), R("trains the spiking student and its control this way from scratch. A spike-rate gate requires every spiking module except the encoder to fire on between 2% and 50% of its steps, so that the model neither goes silent nor saturates.")]));
children.push(P([B("Stage 2 "), R("continues from the Stage 1 weights at half the peak learning rate, with the teacher frozen and run online in the same batch:")]));
children.push(eq("L = L_CE + λ_kd · T² · KL(p_teacher^T ‖ p_student^T) + λ_state · L_state + λ_halt · L_halt + λ_sparse · r_spike", 3));
children.push(P("where KL compares temperature-softened per-packet predictions (T = 2) [4], L_state is the mean squared difference between the standardised states u of the student and h of the teacher on the first, middle and last layer (warmed up over two epochs), and r_spike is the mean spike rate. The plan tunes the four weights in that order on validation (Section 6.5)."));

// ---------------------------------------------------------------- 5 setup
children.push(H1("5. Experimental setup"));
children.push(H2("5.1 Dataset and preprocessing"));
children.push(P("Edge-IIoTset [3] was recorded on a seven-layer IoT/IIoT testbed with normal traffic from ten sensor types and fourteen attacks. We use its packet captures rather than its feature tables. Flows are bidirectional 5-tuples closed on FIN/RST, after 120 s idle, or at 64 packets; one-packet flows are kept, because spoofed-source floods produce them and they are legitimate early-decision cases. Normal captures give Normal flows; in attack captures only flows involving the attacker hosts are labelled with the attack, and other flows are dropped."));
children.push(P("Of 9,984,632 flows seen, 9,193,141 were labelled and 1,213,801 remained after removing duplicate (packet sequence, label) pairs. The split is time-blocked: within each recording, distinct sequences are assigned 70/15/15 to train, validation and test in order of first appearance, so near-identical flows of one attack run do not straddle the split. Training classes are capped at 50,000 flows, evaluation splits likewise, and every flow carries a weight that restores the natural class proportions for weighted metrics. MITM has two flows in total and was excluded, leaving 14 classes. Normalisation statistics are fitted on the training split only."));
children.push(caption("Flows per class and split (Edge-IIoTset)."));
children.push(tbl(["Class", "Train", "Validation", "Test", "Median packets (test)"], [
  ["Normal", "50,000", "50,000", "50,000", "9"],
  ["DDoS UDP", "150", "32", "32", "2"],
  ["DDoS ICMP", "4,343", "931", "931", "2"],
  ["DDoS TCP", "692", "149", "149", "2"],
  ["DDoS HTTP", "10,752", "2,304", "2,304", "3"],
  ["Port scanning", "150", "32", "32", "2"],
  ["OS fingerprinting", "58", "13", "13", "2"],
  ["Vulnerability scanner", "3,022", "648", "648", "6"],
  ["SQL injection", "6,807", "1,458", "1,458", "5"],
  ["XSS", "1,509", "324", "324", "6"],
  ["Uploading", "4,543", "973", "973", "4"],
  ["Password", "50,000", "18,080", "17,980", "5"],
  ["Backdoor", "516", "111", "111", "2"],
  ["Ransomware", "385", "82", "82", "2"],
  [[B("Total")], [B("132,927")], [B("75,137")], [B("75,037")], "8 (all)"],
], [2900, 1500, 1500, 1500, 1900], 18));
children.push(note("Test flows have 7.1 packets on average (90th percentile 10); 202 test flows are longer than the 64 stored packets, 193 of them vulnerability-scanner flows."));
children.push(H2("5.2 Models"));
children.push(caption("Models compared. All sequence models read the same per-packet input and emit per-packet outputs."));
children.push(tbl(["Model", "Description", "Parameters"], [
  ["spiking_mamba", "Selective spiking student (Section 4.4)", "172,841"],
  ["spiking_ssm_nonselective", "RQ1 control: same code, time-invariant Δ, B, C (Section 4.5)", "168,745"],
  ["mamba_teacher", "Full-precision selective SSM (Section 4.3)", "169,295"],
  ["mamba_fixed_k", "The teacher's architecture deciding from a fixed first-k-packet window (RQ2 control)", "169,295"],
  ["transformer", "Causal Transformer encoder [8]", "142,479"],
  ["cnn_lstm", "Convolutional front end and LSTM [22]", "163,471"],
  ["snn", "Plain spiking network with LIF neurons [5]", "124,375"],
  ["xgboost_prefix", "Gradient-boosted trees [7] on features of packet prefixes", "n/a"],
], [2600, 5300, 1400], 18));
children.push(H2("5.3 Metrics"));
children.push(bullet([B("Macro-F1 "), R("over the classes present in the split, every class weighted equally; the headline metric, because the classes are highly imbalanced. Weighted macro-F1 applies the natural-proportion weights.")]));
children.push(bullet([B("F1@k: "), R("macro-F1 when the model has seen only the first k packets (k = 1, 2, 4, 8, …).")]));
children.push(bullet([B("Early detection (ADR 0012). "), R("The detector reads every packet and alerts at the first packet where it halts with an attack class. Per attack class we report the share of flows detected (any attack class), the share whose first alert names the true class, the packets read before the alert and the share alerted before the last packet. The false-alarm rate is the share of Normal flows with an alert at any packet. Long flows are flows of five or more packets, where an alert can come early and still be informed by a few packets.")]));
children.push(bullet([B("Uncertainty. "), R("95% intervals by stratified bootstrap over test flows [20] (1,000 resamples, the same for every model) and exact Clopper–Pearson intervals [9] for rates and false-alarm counts.")]));
children.push(H2("5.4 Protocol"));
children.push(P("Every choice is made on the validation split: the checkpoint (best validation macro-F1), the alert threshold τ (the value with the highest validation rate of correct-class alerts among those whose validation false-alarm rate is within 1%), and the Stage 2 loss weights. The test split is read once per final model. All results use one seed (seed 0)."));
children.push(H2("5.5 Compute"));
children.push(P("Training ran on Kaggle sessions with two NVIDIA T4 GPUs (16 GB each). A Stage 1 epoch of the spiking student takes about 6 minutes on one T4 and a Stage 2 epoch about 7 minutes, because the teacher runs in the same batch. Evaluation ran on a local NVIDIA Quadro T1000 (4 GB)."));

// ---------------------------------------------------------------- 6 results
children.push(H1("6. Results"));
children.push(H2("6.1 Classification performance"));
children.push(caption("Test results of all models (seed 0). Halting F1 and packets read use a fixed τ = 0.9 and count the first halt of any class."));
children.push(tbl(["Model", "Val F1", "Test F1", "Weighted", "F1@1", "F1@4", "F1@8", "Halting F1", "Packets read", "Spike rate"], [
  ["transformer", "0.893", "0.890", "0.885", "0.549", "0.837", "0.890", "0.869", "1.7", "—"],
  ["mamba_fixed_k", "0.889", "0.880", "0.862", "0.556", "0.855", "0.880", "0.883", "1.6", "—"],
  ["mamba_teacher", "0.886", "0.874", "0.871", "0.549", "0.843", "0.874", "0.868", "1.7", "—"],
  ["cnn_lstm", "0.893", "0.860", "0.854", "0.544", "0.825", "0.860", "0.859", "1.6", "—"],
  ["xgboost_prefix", "0.905", "0.853", "0.840", "0.544", "0.845", "0.853", "0.860", "2.3", "—"],
  ["spiking_mamba, Stage 1", "0.829", "0.800", "0.790", "0.547", "0.787", "0.800", "0.821", "1.7", "0.179"],
  ["spiking_ssm_nonsel., Stage 1", "0.822", "0.800", "0.787", "0.557", "0.787", "0.800", "0.805", "1.8", "0.181"],
  ["snn", "0.823", "0.798", "0.789", "0.543", "0.784", "0.798", "0.799", "1.7", "0.080"],
  ["spiking_mamba, Stage 2", v(S2.sm.val), v(S2.sm.test), v(S2.sm.w), v(S2.sm.f1), v(S2.sm.f4), v(S2.sm.f8), v(S2.sm.halt), v(S2.sm.pk), v(S2.sm.spike)],
  ["spiking_ssm_nonsel., Stage 2", v(S2.ns.val), v(S2.ns.test), v(S2.ns.w), v(S2.ns.f1), v(S2.ns.f4), v(S2.ns.f8), v(S2.ns.halt), v(S2.ns.pk), v(S2.ns.spike)],
], [2500, 700, 700, 800, 650, 650, 650, 850, 850, 750], 16));
children.push(P("The conventional sequence models reach 0.86 to 0.89 test macro-F1; the Mamba teacher scores 0.874. Both spiking students reach 0.800, level with the plain SNN, and both pass the spike-rate gate, with spiking layers active on about 18% of steps. No model can decide well from one packet (F1@1 ≈ 0.55 for all); by the fourth packet the models reach 0.78 to 0.86, close to their end-of-flow score."));
children.push(H2("6.2 Per-class results"));
children.push(caption("Per-class test F1."));
children.push(tbl(["Model", "Nor.", "UDP", "ICMP", "TCP", "HTTP", "Port", "OS", "Vuln", "SQLi", "XSS", "Upl.", "Pass", "Back", "Rans"], [
  ["transformer", "1.00", "1.00", "1.00", "1.00", "0.96", "1.00", "1.00", "0.96", "0.97", "0.94", "0.91", "1.00", "0.00", "0.72"],
  ["mamba_fixed_k", "1.00", "1.00", "1.00", "1.00", "0.99", "1.00", "0.84", "0.97", "0.97", "0.85", "0.92", "0.99", "0.00", "0.79"],
  ["mamba_teacher", "1.00", "1.00", "1.00", "1.00", "0.85", "1.00", "1.00", "0.93", "0.97", "0.91", "0.92", "0.98", "0.01", "0.66"],
  ["cnn_lstm", "1.00", "1.00", "1.00", "1.00", "0.74", "1.00", "1.00", "0.58", "0.95", "0.95", "0.75", "1.00", "0.35", "0.73"],
  ["xgboost_prefix", "1.00", "0.90", "1.00", "1.00", "0.74", "1.00", "1.00", "0.56", "0.96", "0.98", "0.91", "1.00", "0.39", "0.50"],
  ["spiking_mamba", "1.00", "1.00", "1.00", "1.00", "0.77", "0.98", "1.00", "0.87", "0.71", "0.95", "0.89", "0.99", "0.00", "0.04"],
  ["spiking_ssm_nonsel.", "1.00", "1.00", "1.00", "1.00", "0.78", "0.97", "0.96", "0.95", "0.60", "0.94", "0.66", "0.98", "0.35", "0.00"],
  ["snn", "1.00", "1.00", "1.00", "1.00", "0.81", "1.00", "0.93", "0.66", "0.85", "0.94", "0.89", "0.99", "0.00", "0.09"],
], [1840, 530, 530, 530, 530, 540, 530, 530, 540, 540, 530, 540, 540, 550, 550], 16));
children.push(note("Nor.: Normal; UDP, ICMP, TCP, HTTP: DDoS floods; Port: port scanning; OS: OS fingerprinting; Vuln: vulnerability scanner; SQLi: SQL injection; Upl.: uploading; Pass: password; Back: backdoor; Rans: ransomware. Stage 1 checkpoints for the spiking models."));
children.push(P("Normal traffic, the four DDoS floods and password attacks are solved by every model. The models differ on DDoS HTTP, the vulnerability scanner, SQL injection, uploading, backdoor and ransomware. Against the teacher, the spiking students lose mainly on ransomware, SQL injection and DDoS HTTP."));
children.push(P([B("Backdoor and ransomware are limited by the labels. "), R("In the raw data, identical packet sequences carry different labels: 326 distinct inputs are labelled both backdoor and uploading, and 123 both ransomware and uploading. These classes also have only 111 and 82 test flows. Most models score near zero on backdoor, and the two classes are 2 of the 14 terms of the macro-F1, so they cap the attainable score for every model.")]));
children.push(H2("6.3 Training stability of the spiking block"));
children.push(P("The first full training of the spiking students produced test macro-F1 values of 0.160 (selective) and 0.295 (non-selective). Two defects were responsible; after the fixes both students reach 0.800 (Table 6)."));
children.push(caption("Effect of the two fixes on the spiking students (test macro-F1)."));
children.push(tbl(["Model", "Before the fixes", "After the fixes"], [
  ["spiking_mamba", "0.160", "0.800"],
  ["spiking_ssm_nonselective", "0.295", "0.800"],
], [4300, 2500, 2500]));
children.push(spacer());
children.push(P([B("Normalisation inside the recurrent loop. "), R("The original block applied batch normalisation inside the per-packet loop. In training each packet position was normalised with its own batch statistics, padding included; in evaluation the running averages described a different quantity. On the training flows themselves, accuracy in evaluation mode was 0.31 against 0.66 with batch statistics. Pooling the statistics over the real packets of the whole sequence makes training and evaluation compute the same function; a float64 regression test checks the agreement and fails on the old block. Running the block over the whole sequence in phases also halved the work per training step.")]));
children.push(P([B("Step-size gradient. "), R("The step size was bounded by a clamp with an identity slope, so the gradient with respect to its raw parameter grew like 1/Δ for small steps. Gradient norms reached 20 to 4,000, 99% of them on the step-size projection, and the selective student diverged. Parameterising the step size through a softplus, as in the teacher, keeps the raw gradient bounded (in a unit test: 1.4 against 288 for the clamp at the smallest step) and brought gradient norms below 1.")]));
children.push(H2("6.4 Early detection (RQ2)"));
children.push(P("Table 7 gives the streaming results with each model's threshold chosen on validation. Re-evaluating the seven saved checkpoints reproduced their stored validation and test numbers exactly. XGBoost is excluded because it is not a streaming model and its last-packet decision knows that the flow has ended."));
children.push(caption("Early detection on the test split, macro over the 13 attack classes (95% intervals). Long flows: five or more packets."));
children.push(tbl(["Model", "τ (val)", "False alarms", "Detected", "Correct class", "Packets to alert", "Correct, long flows", "Packets, long flows"], [
  ["spiking_mamba", "0.65", "1 / 50,000", "99.1% [98.9, 99.2]", "77.3% [76.9, 77.8]", "1.75", "89.8% [88.8, 90.9]", "2.82"],
  ["spiking_ssm_nonsel.", "0.75", "0 / 50,000", "75.6% [75.4, 75.8]", "70.1% [69.7, 70.6]", "2.07", "89.4% [88.3, 90.4]", "2.83"],
  ["mamba_teacher", "0.75", "0 / 50,000", "81.2% [80.9, 81.5]", "76.2% [75.9, 76.6]", "2.13", "95.2% [94.4, 95.8]", "3.00"],
  ["mamba_fixed_k", "0.90", "7 / 50,000", "79.8% [79.6, 80.1]", "76.9% [76.4, 77.3]", "2.09", "93.3% [92.5, 94.3]", "3.05"],
  ["cnn_lstm", "0.85", "0 / 50,000", "80.4% [80.2, 80.6]", "75.5% [75.2, 75.8]", "2.07", "95.7% [95.0, 96.3]", "3.05"],
  ["transformer", "0.85", "0 / 50,000", "80.2% [80.1, 80.4]", "78.2% [78.0, 78.5]", "2.16", "96.2% [95.7, 96.8]", "3.21"],
  ["snn", "0.85", "0 / 50,000", "74.1% [73.8, 74.5]", "73.2% [72.8, 73.5]", "2.19", "92.0% [91.1, 92.8]", "3.29"],
], [1700, 650, 1050, 1300, 1300, 950, 1300, 1050], 16));
children.push(P("The selective student detects almost every attack flow (99.1%) and its first alert names the correct attack on 77.3%; on long flows the rate rises to 89.8% and the alert comes after 2.8 packets on average, 41% of the way into the flow, with 99.9% of its alerts before the last packet. The full-precision models are more accurate on long flows (92 to 96% correct) but alert slightly later (3.0 to 3.3 packets). After Stage 1, over all flows, the selective student detects 23.5 percentage points more attack flows than its non-selective control and names the correct class 7.2 points more often; Section 7.1 shows that this difference does not persist after Stage 2."));
children.push(caption("Correct-class alerts per attack class, test, all flows (95% exact intervals)."));
children.push(tbl(["Attack class", "Flows", "spiking_mamba", "spiking_ssm_nonsel.", "mamba_teacher"], [
  ["DDoS HTTP", "2,304", "92.7% [91.6, 93.7]", "59.4% [57.4, 61.4]", "67.6% [65.6, 69.5]"],
  ["Vulnerability scanner", "648", "87.5% [84.7, 89.9]", "86.0% [83.0, 88.5]", "86.6% [83.7, 89.1]"],
  ["SQL injection", "1,458", "71.5% [69.1, 73.8]", "55.1% [52.5, 57.7]", "81.0% [78.9, 83.0]"],
  ["XSS", "324", "61.7% [56.2, 67.0]", "61.7% [56.2, 67.0]", "93.8% [90.6, 96.2]"],
  ["Uploading", "973", "93.2% [91.5, 94.7]", "58.9% [55.7, 62.0]", "63.6% [60.5, 66.6]"],
  ["Password", "17,980", "98.8% [98.6, 98.9]", "90.8% [90.4, 91.3]", "98.5% [98.3, 98.7]"],
  ["Backdoor / ransomware", "111 / 82", "0% / 0% (all detected)", "0% / 0% (none detected)", "0% / 0% (1.8% / 0% detected)"],
  ["DDoS UDP/ICMP/TCP, scans", "13 to 931", "100%", "100%", "100%"],
], [2300, 1100, 2000, 1950, 1950], 17));
children.push(caption("Selective student by stored flow length, test."));
children.push(tbl(["Packets", "Attack flows", "Detected", "Correct class", "Before last packet", "Packets to alert", "Share of flow read", "False alarms"], [
  ["1–2", "2,191", "90.8%", "75.1%", "66.1%", "1.24", "0.64", "1 / 148"],
  ["3–4", "7,412", "99.9%", "94.2%", "57.9%", "2.55", "0.79", "0 / 4,967"],
  ["5–8", "13,911", "100.0%", "97.9%", "100.0%", "2.63", "0.44", "0 / 17,989"],
  ["9–16", "1,168", "100.0%", "99.9%", "100.0%", "2.96", "0.32", "0 / 26,891"],
  ["17+", "355", "100.0%", "100.0%", "100.0%", "2.91", "0.08", "0 / 5"],
], [1100, 1100, 1000, 1100, 1300, 1100, 1300, 1300], 17));
children.push(P("The number of packets needed before an alert hardly grows with flow length (2.6 to 3.0 packets from 5 to 64 packets), so the share of the flow read falls from 0.79 to 0.08: the decision is made at the start of the flow."));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
  children: [new ImageRun({ type: "png", data: fs.readFileSync(FIG), transformation: { width: 620, height: Math.round(620 * 572 / 1950) } })] }));
figNo += 1;
children.push(new Paragraph({ spacing: { after: 160 }, children: [
  new TextRun({ text: `Figure ${figNo}. `, font: FONT, size: 19, bold: true, color: NAVY }),
  new TextRun({ text: "Test curves over the threshold τ for every streaming model after Stage 1: correct-class (solid) and any-attack (dashed) alert rates, packets to the first alert, and benign false alarms. Stars mark the τ chosen on validation. These are curves, not tuned results.", font: FONT, size: 19, color: GREY })] }));
children.push(caption("The trade-off over τ for the selective student (macro over attack classes)."));
children.push(tbl(["τ", "Val correct class", "Test detected", "Test correct class", "Packets to alert", "Correct, long flows", "Decide-once macro-F1"], [
  ["0 (no halting head)", "51.7%", "100.0%", "51.7%", "1.00", "21.8%", "0.547"],
  ["0.5", "52.2%", "99.4%", "54.1%", "1.11", "23.1%", "0.598"],
  ["0.65 (chosen)", "77.5%", "99.1%", "77.3%", "1.75", "89.8%", "0.795"],
  ["0.8", "73.3%", "79.4%", "74.1%", "1.97", "89.9%", "0.800"],
  ["0.9", "72.5%", "74.2%", "73.4%", "2.19", "93.2%", "0.821"],
  ["0.99", "53.4%", "52.3%", "52.2%", "2.83", "67.8%", "0.802"],
], [1700, 1300, 1200, 1300, 1200, 1300, 1300], 17));
children.push(P("Without the halting head (τ = 0) the student alerts on the first packet and is right only about half the time: the first packet of SQL injection, XSS and uploading flows is the TCP SYN, which the model reads as a password attack, the largest attack class. The halting head defers the alert to the packets that carry the evidence. Above τ = 0.65 the short attack flows stop reaching the threshold and are no longer alerted on."));
children.push(H2("6.5 Stage 2: tuning the distillation weights"));
children.push(P("The plan tunes the Stage 2 weights by coordinate search on validation, in the order λ_kd (0.5, 1.0, 2.0), λ_state (0, 0.1, 0.3), λ_halt (0.05, 0.1, 0.3) and λ_sparse (0, 0.01, 0.05), with 8 epochs per run and the plan's preset value as each round's reference. A candidate replaces the reference only if it improves validation macro-F1 by more than 0.002. Tuning runs never compute the test split."));
children.push(P("In the first search the reference run of round 1 ran out of GPU memory, because two Stage 2 jobs, each holding a student and a teacher, had been placed on one 16 GB GPU; the search stopped there. The two completed runs are in Table 11. The final runs therefore use the plan's preset weights (λ_kd = 1.0, λ_state = 0.1, λ_halt = 0.1, λ_sparse = 0), which were fixed before any Stage 2 result existed; none was chosen on test. Both students use the same weights, keeping the RQ1 comparison fair."));
children.push(caption("Completed Stage 2 tuning runs (selective student, validation, best of 8 epochs)."));
children.push(tbl(["λ_kd", "Validation macro-F1", "Note"], [
  ["0.5", "0.826 (epoch 4)", "one spiking module left the 2–50% spike-rate band from epoch 4"],
  ["1.0 (reference)", "—", "out of GPU memory after the first epoch (0.824 at that point)"],
  ["2.0", "0.825 (epoch 5)", ""],
  ["Stage 1 student (no distillation)", "0.829", "for comparison"],
], [2600, 2400, 4300], 18));
children.push(spacer());
children.push(P("Within 8 epochs distillation did not raise the validation score above Stage 1; the differences of 0.003 to 0.004 are too small to separate from seed-to-seed variation with one seed."));
children.push(H2("6.6 Stage 2: final results"));
children.push(P("Both students were trained for 20 epochs with the preset weights, one per GPU (about 2.5 hours each), and the test split was read once at the best-validation epoch (epoch 10 for the selective student, 12 for the control). Table 4 includes their test results; Tables 12 and 13 give the per-class and early-detection results."));
children.push(caption("Per-class test F1 after Stage 2, for the classes where the models differ."));
children.push(tbl(["Model", "DDoS HTTP", "Vuln. scanner", "SQL injection", "XSS", "Uploading", "Backdoor", "Ransomware"], [
  ["spiking_mamba, Stage 2", v(S2.sm_pc.http), v(S2.sm_pc.vuln), v(S2.sm_pc.sqli), v(S2.sm_pc.xss), v(S2.sm_pc.upl), v(S2.sm_pc.back), v(S2.sm_pc.rans)],
  ["spiking_ssm_nonsel., Stage 2", v(S2.ns_pc.http), v(S2.ns_pc.vuln), v(S2.ns_pc.sqli), v(S2.ns_pc.xss), v(S2.ns_pc.upl), v(S2.ns_pc.back), v(S2.ns_pc.rans)],
  ["spiking_mamba, Stage 1", "0.77", "0.87", "0.71", "0.95", "0.89", "0.00", "0.04"],
  ["spiking_ssm_nonsel., Stage 1", "0.78", "0.95", "0.60", "0.94", "0.66", "0.35", "0.00"],
  ["mamba_teacher", "0.85", "0.93", "0.97", "0.91", "0.92", "0.01", "0.66"],
], [2500, 980, 1000, 1000, 900, 980, 960, 980], 17));
children.push(caption("Early detection after Stage 2 (test, τ chosen on each model's own validation outputs)."));
children.push(tbl(["Model", "τ (val)", "False alarms", "Detected", "Correct class", "Packets to alert", "Correct, long flows", "Packets, long flows"], [
  ["spiking_mamba, Stage 2", v(S2.rq2_sm.tau), v(S2.rq2_sm.far), v(S2.rq2_sm.det), v(S2.rq2_sm.cor), v(S2.rq2_sm.pta), v(S2.rq2_sm.cor5), v(S2.rq2_sm.pta5)],
  ["spiking_ssm_nonsel., Stage 2", v(S2.rq2_ns.tau), v(S2.rq2_ns.far), v(S2.rq2_ns.det), v(S2.rq2_ns.cor), v(S2.rq2_ns.pta), v(S2.rq2_ns.cor5), v(S2.rq2_ns.pta5)],
  ["spiking_mamba, Stage 1", "0.65", "1 / 50,000", "99.1%", "77.3%", "1.75", "89.8%", "2.82"],
  ["mamba_teacher", "0.75", "0 / 50,000", "81.2%", "76.2%", "2.13", "95.2%", "3.00"],
], [2100, 800, 1100, 1000, 1100, 1000, 1200, 1000], 16));
if (S2.reading) { for (const p of S2.reading) children.push(P(p)); }
else children.push(pendingBox("reading of the Stage 2 results: change against Stage 1 and the teacher, per-class effect, early detection."));

// ---------------------------------------------------------------- 7 discussion
children.push(H1("7. Discussion"));
children.push(H2("7.1 Does selectivity survive spiking? (RQ1)"));
children.push(P("At the end of the flow the two spiking students are indistinguishable after both training stages (0.800 and 0.800 after Stage 1; 0.805 and 0.810 after Stage 2). In streaming detection they differ, but not consistently. After Stage 1 the selective student detected 23.5 points more attack flows over all flows (99.1% against 75.6%) while both named the correct class on about 89.5% of long flows. After Stage 2 the all-flow comparison reverses (73.9% against 99.7% detected), while on long flows the selective student is now 7.4 points [6.4, 8.3] more often correct."));
children.push(P("Most of the all-flow difference follows the threshold chosen on validation: at a high threshold the short attack flows never trigger an alert, so the all-flow detection rate largely reflects where τ lands rather than what the model knows. The correct-class rate on long flows is the more stable measure, and on it the selective student is level with its control after Stage 1 and ahead of it after Stage 2. This is suggestive but not conclusive: with one seed, a difference between two training runs cannot be separated from run-to-run variation. The plan's five seeds per model and paired tests are needed to settle RQ1."));
children.push(H2("7.2 How early can it decide? (RQ2)"));
children.push(P("All streaming models decide early on Edge-IIoTset: two to three packets suffice for most attacks, and on long flows the spiking student reads 41% of the flow before alerting. The halting head is essential: without it the first packet, often a TCP SYN shared by several attacks, produces a confident but wrong alert. The student's remaining gap to the teacher on long flows (5.4 points) is concentrated in XSS: all 124 XSS flows it misnames begin with a first packet identical, byte for byte, to SQL injection, uploading or password flows, and 110 share their first two packets. The spiking students alert on that shared opening; the teacher waits for more evidence and is right on 93.8%. Learning when to wait is therefore the target of distillation."));
children.push(H2("7.3 Effect of distillation"));
if (S2.discussion) children.push(P(S2.discussion)); else children.push(pendingBox("whether Stage 2 closes part of the gap to the teacher and changes the XSS behaviour."));
children.push(H2("7.4 What the dataset can and cannot show"));
children.push(P("Two properties of Edge-IIoTset bound what these results mean. First, benign traffic was recorded from separate sensor captures, so the first packet already separates benign from attack flows; the near-zero false-alarm rates (at most 7 in 50,000) say more about the dataset than about deployment. Second, many attack classes are two-packet flows, for which “early” can only mean the first packet, and two classes share identical inputs with a third. Results on a second dataset with mixed benign and attack traffic are needed before quoting false-alarm rates or early-detection gains for a real network."));
children.push(H2("7.5 The accuracy cost of spiking"));
children.push(P("The spiking students trail the full-precision teacher by 0.074 macro-F1 at the end of the flow, which is the price of binary activations at this size. The gap is concentrated in a few classes (ransomware, SQL injection, DDoS HTTP) and is smaller in early detection, where the student matches the teacher's overall correct-class rate (77.3% against 76.2%) while alerting earlier. Whether the energy saved by spiking justifies the gap is the subject of RQ3."));

// ---------------------------------------------------------------- 8 limitations
children.push(H1("8. Limitations and threats to validity"));
children.push(bullet([B("One seed. "), R("All models were trained once. The intervals in Section 6.4 cover variation over test flows, not over training runs, so differences between models of a few points, including the RQ1 comparison, are not yet established.")]));
children.push(bullet([B("Stage 2 weights not tuned. "), R("The final Stage 2 runs use the plan's preset weights because the tuning search did not complete (Section 6.5).")]));
children.push(bullet([B("One dataset. "), R("All results are on Edge-IIoTset; cross-dataset transfer (RQ4) is not yet measured.")]));
children.push(bullet([B("Label conflicts and small classes. "), R("Backdoor, ransomware and uploading share identical inputs; OS fingerprinting has 13 test flows, so even 13 of 13 correct has an interval of 75 to 100%.")]));
children.push(bullet([B("Benign separability. "), R("Benign and attack traffic come from different captures, which makes benign flows easy and false alarms rare (Section 7.4).")]));
children.push(bullet([B("Threshold rule chosen after inspection. "), R("The rule for choosing τ was revised after the first rule (lowest τ within the false-alarm budget) proved degenerate, since no τ exceeds the budget. The revision is visible on validation alone and every τ is chosen on validation, but the exploratory output that prompted it also showed test values; ADR 0012 records this.")]));
children.push(bullet([B("Energy not yet measured. "), R("Spike rates are reported, but operation counts, energy and edge latency (RQ3) are future work, so no efficiency claim is made here.")]));

// ---------------------------------------------------------------- 9 conclusion
children.push(H1("9. Conclusion and future work"));
children.push(P("We built a selective spiking state-space detector that reads network flows packet by packet and decides when to alert, together with a leakage-aware packet pipeline and an evaluation protocol in which every choice is made on validation data. After fixing two training defects specific to spiking state-space blocks, the student reaches 0.800 test macro-F1 on Edge-IIoTset with sparse activity, detects 99.1% of attack flows as attacks, and on flows of five or more packets names the correct attack on 89.8% after reading 41% of the flow. The selective student and a matched non-selective control tie at the end of the flow; in streaming their difference depends on the training stage and the alert threshold, and on long flows the selective student is level with or ahead of its control."));
children.push(new Paragraph({ spacing: { after: 120, line: 276 }, children: [orPending(S2.conclusion, "Stage 2 conclusion")] }));
children.push(P("Next steps follow the research plan: complete the Stage 2 tuning search and repeat the final runs if the chosen weights differ; train five seeds of the RQ1 pair and test the differences; measure operation counts, energy and latency on a Raspberry Pi (RQ3); and evaluate zero-day detection and transfer to a second dataset (RQ4)."));

for (let i = children.length - 1; i >= 0; i--) if (children[i] instanceof Table) children.splice(i + 1, 0, new Paragraph({ spacing: { after: 80 }, children: [] }));
// ---------------------------------------------------------------- references
children.push(H1("References"));
const refs = [
  "A. Gu and T. Dao. Mamba: Linear-time sequence modeling with selective state spaces. arXiv:2312.00752, 2023.",
  "A. Gu, K. Goel and C. Ré. Efficiently modeling long sequences with structured state spaces. ICLR, 2022.",
  "M. A. Ferrag, O. Friha, D. Hamouda, L. Maglaras and H. Janicke. Edge-IIoTset: A new comprehensive realistic cyber security dataset of IoT and IIoT applications for centralized and federated learning. IEEE Access, 10, 2022.",
  "G. Hinton, O. Vinyals and J. Dean. Distilling the knowledge in a neural network. arXiv:1503.02531, 2015.",
  "E. O. Neftci, H. Mostafa and F. Zenke. Surrogate gradient learning in spiking neural networks. IEEE Signal Processing Magazine, 36(6), 2019.",
  "A. Graves. Adaptive computation time for recurrent neural networks. arXiv:1603.08983, 2016.",
  "T. Chen and C. Guestrin. XGBoost: A scalable tree boosting system. KDD, 2016.",
  "A. Vaswani, N. Shazeer, N. Parmar, J. Uszkoreit, L. Jones, A. N. Gomez, Ł. Kaiser and I. Polosukhin. Attention is all you need. NeurIPS, 2017.",
  "C. J. Clopper and E. S. Pearson. The use of confidence or fiducial limits illustrated in the case of the binomial. Biometrika, 26(4), 1934.",
  "M. Horowitz. Computing's energy problem (and what we can do about it). IEEE ISSCC, 2014.",
  "S. Y. Lee et al. SpikeMamba. MICCAI 2026, LNCS, pp. 565–575, doi:10.1007/978-3-032-38260-3_54.",
  "Huang et al. SpikingMamba. Transactions on Machine Learning Research, 2026. arXiv:2510.04595.",
  "S. Shen et al. SpikingSSMs: Learning long sequences with sparse and parallel spiking state space models. AAAI, 2025.",
  "Zhong et al. SPikE-SSM. IEEE Transactions on Cognitive and Developmental Systems, 2026. arXiv:2410.17268.",
  "Z. Tang. NeuronSpark. arXiv:2603.16148, 2026.",
  "Meyer et al. A diagonal structured state space model on Loihi 2 for efficient streaming sequence processing. NeurIPS 2024 workshop. arXiv:2409.15022.",
  "J. Chen et al. SpikMamba. ACM MMAsia, 2024. arXiv:2410.16746.",
  "I. Loshchilov and F. Hutter. Decoupled weight decay regularization. ICLR, 2019.",
  "L. N. Smith and N. Topin. Super-convergence: Very fast training of neural networks using large learning rates. SPIE Defense + Commercial Sensing, 2019.",
  "B. Efron and R. J. Tibshirani. An Introduction to the Bootstrap. Chapman & Hall, 1993.",
  "S. Ioffe and C. Szegedy. Batch normalization: Accelerating deep network training by reducing internal covariate shift. ICML, 2015.",
  "S. Hochreiter and J. Schmidhuber. Long short-term memory. Neural Computation, 9(8), 1997.",
];
refs.forEach((r, i) => children.push(new Paragraph({ spacing: { after: 80, line: 252 }, indent: { left: 560, hanging: 560 },
  children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 20 }), new TextRun({ text: r, font: FONT, size: 20 })],
  tabStops: [{ type: "left", position: 560 }] })));

// ---------------------------------------------------------------- appendices
children.push(H1("Appendix A. Hyper-parameters"));
children.push(tbl(["Setting", "Value"], [
  ["Layers / model width / inner width / state size", "4 / 64 / 128 / 16 (teacher and spiking models)"],
  ["Convolution width", "4 (causal, depthwise)"],
  ["Step size Δ", "initialised in [0.001, 0.1]; student: softplus, floor 10⁻⁴, clip 0.5"],
  ["LIF neurons", "threshold 1.0 (learned), leak 0.5, soft reset, arctangent surrogate (α = 2)"],
  ["Encoder", "4 thermometer levels on packet 1; delta threshold initialised at 0.1; 64 bytes as 8 bit-planes"],
  ["Optimiser", "AdamW, weight decay 0.01, one-cycle schedule, peak learning rate 2·10⁻³ (Stage 2: 10⁻³)"],
  ["Batch size / epochs / gradient clip", "256 / 20 / 1.0"],
  ["Loss", "per-packet cross-entropy, position weight growth 0.5, class weights ∝ frequency^−0.5, λ_halt = 0.1"],
  ["Stage 2", "λ_kd = 1.0 (T = 2), λ_state = 0.1 (3 layers, 2-epoch warm-up), λ_sparse = 0"],
  ["Spike-rate gate", "every spiking module except the encoder within [0.02, 0.5]"],
  ["Early-detection evaluation", "τ grid 0 to 0.999; 1% false-alarm budget on validation; 1,000 bootstrap resamples"],
], [3600, 5700], 18));
children.push(H1("Appendix B. Reproducibility"));
children.push(P("All code, configurations and decision records are in the repository. Design decisions are recorded as ADRs in docs/decisions/; the ones referred to here are ADR 0008 (input view and evaluation protocol), ADR 0009 (single dataset), ADR 0010 (pooled normalisation), ADR 0011 (softplus step size) and ADR 0012 (early-detection metrics). The test suite (198 tests) pins the recurrences, the train/evaluation agreement, the metric definitions and the selection on validation."));
children.push(...code([
  "python -m spiky.train.train_teacher configs/train/baseline.yaml          # one model",
  "python scripts/kaggle/prepare.py --config configs/baselines/stage2.yaml ...  # Kaggle batch",
  "python scripts/eval/early_detection.py --run-root runs/baselines \\",
  "    --models spiking_mamba spiking_ssm_nonselective mamba_teacher --out runs/rq2_early_detection/stage1",
]));

const doc = new Document({
  creator: "Ahmad Ali",
  title: "Spiking Mamba for Streaming Network Intrusion Detection: project report",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: NAVY },
        paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: ACCENT },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 23, bold: true, color: NAVY },
        paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [ { reference: "bullets", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 300 } } } } ] } ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1300, right: 1300 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "Spiking Mamba for Streaming Network Intrusion Detection   ·   ", font: FONT, size: 18, color: GREY }),
                 new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 18, color: GREY })] })] }) },
    children,
  }],
});
const OUT = process.argv[2] || path.join(__dirname, "..", "Spiky_Project_Report_Edge-IIoTset.docx");
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(OUT, buf); console.log("wrote", OUT, buf.length, "bytes"); });
