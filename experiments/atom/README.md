# Finding both sources in short notes

Character search found every required note for **38 of 40 questions** within three results. At five results it covered all 40.

| Method | One source @3 | Two sources @3 | All @3 | All @5 |
|---|---:|---:|---:|---:|
| Word TF-IDF |28/30|7/10|35/40|39/40|
| Character TF-IDF |30/30|8/10|38/40|40/40|
| Weighted fusion |29/30|8/10|37/40|40/40|
| BM25 (k1=1.2, b=0.75) |28/30|7/10|35/40|38/40|

A hit requires every annotated passage. On question 35 the first fusion result mentions the dataset, but the required GemNet evidence ranks fifth.

## Reproduce

```sh
python -m experiments.atom_eval
python -m experiments.atom_eval --case 35 --mode fusion
```

[Passages](passages.psv) use one-based row IDs. Keep their order fixed. The index sees only names and text. [Questions](questions.psv) include the expected IDs and answers.

These are development notes from related abstracts. [Full PDF results](semantic.md) differ.

<details>
<summary>Optional generation protocol</summary>

1. Compare `all` with `fusion` and `bm25` using the same model in fresh sessions. Send only the JSON.
2. Shuffle case order. Record settings, timing, date and raw output.
3. Save one JSON object per mode. Use keys `"1"` through `"50"` and values like `{"answer":"text","citations":[1,2]}`.

```sh
python -m experiments.atom_eval --mode fusion --score responses.json
```

- Cases 1–40 score exact answers and citation sets. Check paraphrases manually.
- Cases 41–50 remove the supporting note before indexing. The expected response is `UNKNOWN`.

</details>

<details>
<summary>Source abstracts in passage order</summary>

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

</details>
