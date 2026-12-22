# Does retrieval preserve both sides of a comparison?

From the repository root run `python -m experiments.atom_eval`.
Each row of passages.psv is an arXiv ID, model or dataset name, and a short
paraphrase of part of the abstract. Each row of questions.psv holds required
passage numbers, the question and the reference answer. Numbering starts at 1.
Keep row order fixed. Only passage text and names are indexed.

A hit requires **every** annotated passage in the first k results. IDs represent
passages rather than pages. Python 3.12, scikit-learn 1.8.0, no learned reranker.

| Method | One source @3 | Two sources @3 | All @3 | All @5 |
|---|---:|---:|---:|---:|
| Word TF-IDF |28/30|7/10|35/40|39/40|
| Character TF-IDF |30/30|8/10|38/40|40/40|
| Weighted fusion |29/30|8/10|37/40|40/40|
| BM25 (k1=1.2, b=0.75) |28/30|7/10|35/40|38/40|

Fusion misses questions 11, 35 and 37 at k=3. On 35 the collision dataset
is named in the first hit, but the GemNet evidence ranks fifth. A correct
short answer can hide this gap. Increasing k adds context cost.

## Paired generation experiment

Run `python -m experiments.atom_eval --case 35 --mode fusion`. Compare
`all` (full context) with `fusion` and `bm25` (top three). Send only the
JSON to the same model in separate fresh sessions without browsing. Shuffle
case order and record model version, settings, date, timing and raw responses.
Cases 41–50 repeat ten questions after removing their supporting passage before
indexing. UNKNOWN is relative to the supplied evidence. These controls are
excluded from retrieval scores. No model outputs have been collected yet.

Save one JSON object per mode keyed by case numbers "1" through "50".
Each value has the form `{"answer":"text","citations":[1,2]}`.
Run `python -m experiments.atom_eval --mode fusion --score responses.json`.
Correct and over_abstained count exact answers and UNKNOWN on the first 40.
Grounded requires the correct answer and the exact visible gold citation set.
Abstained counts UNKNOWN on the last ten. Inspect synonyms, alternate evidence
and formatting errors manually. Citation matching does not check entailment.

This development set uses related papers, repeated facts and manually written
questions. Performance on full PDFs, new paper families and calibrated risk
remains open. Keep this set out of final validation.

## Sources (abstracts in passage order)

- [SchNet: A continuous-filter convolutional neural network for modeling quantum interactions](https://arxiv.org/abs/1706.08566)
- [Equivariant message passing for the prediction of tensorial properties and molecular spectra](https://arxiv.org/abs/2102.03150)
- [Directional Message Passing for Molecular Graphs](https://arxiv.org/abs/2003.03123)
- [Fast and Uncertainty-Aware Directional Message Passing for Non-Equilibrium Molecules](https://arxiv.org/abs/2011.14115)
- [E(n) Equivariant Graph Neural Networks](https://arxiv.org/abs/2102.09844)
- [E(3)-Equivariant Graph Neural Networks for Data-Efficient and Accurate Interatomic Potentials](https://arxiv.org/abs/2101.03164)
- [GemNet: Universal Directional Graph Neural Networks for Molecules](https://arxiv.org/abs/2106.08903)
- [MACE: Higher Order Equivariant Message Passing Neural Networks for Fast and Accurate Force Fields](https://arxiv.org/abs/2206.07697)
- [The Design Space of E(3)-Equivariant Atom-Centered Interatomic Potentials](https://arxiv.org/abs/2205.06643)
- [Learning Local Equivariant Representations for Large-Scale Atomistic Dynamics](https://arxiv.org/abs/2204.05249)
- [TorchMD-NET: Equivariant Transformers for Neural Network based Molecular Potentials](https://arxiv.org/abs/2202.02541)
- [The Open Catalyst 2020 (OC20) Dataset and Community Challenges](https://arxiv.org/abs/2010.09990)
- [The Open Catalyst 2022 (OC22) Dataset and Challenges for Oxide Electrocatalysts](https://arxiv.org/abs/2206.08917)
- [A Universal Graph Deep Learning Interatomic Potential for the Periodic Table](https://arxiv.org/abs/2202.02450)
- [A foundation model for atomistic materials chemistry](https://arxiv.org/abs/2401.00096)
