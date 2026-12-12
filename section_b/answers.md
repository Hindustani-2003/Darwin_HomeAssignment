# LoRA and attention calculations

## Q1

For a linear projection with input width `d_in` and output width `d_out`, LoRA adds `r(d_in + d_out)` trainable parameters. Here `r=32`.

| Projection | Shape | Parameters per layer |
|---|---:|---:|
| q | 2048 x 2048 | 32(2048+2048) = 131,072 |
| k | 2048 x 512 | 32(2048+512) = 81,920 |
| v | 2048 x 512 | 81,920 |
| o | 2048 x 2048 | 131,072 |
| gate | 2048 x 8192 | 327,680 |
| up | 2048 x 8192 | 327,680 |
| down | 8192 x 2048 | 327,680 |

Total per layer = **1,409,024**. Across 16 layers: `16 x 1,409,024` = **22,544,384 trainable LoRA parameters**. There are no trainable biases.

## Q2

Standard LoRA scaling is `alpha/r = 32/32 = 1`. rsLoRA uses `alpha/sqrt(r) = 32/sqrt(32) = 5.656854...` (about **5.657**).

## Q3

Without scaling, a dot product of `d_k` independent unit-variance products has variance `d_k`; its standard deviation is `sqrt(d_k)`. With head size 64, `std(q dot k) = sqrt(64) = 8`. Dividing by `sqrt(d_k)` returns logits to an order-one scale, preventing softmax saturation and weak gradients as head width changes.

## Q4

LoRA adds `scale * B A` to the base weight. Initialising `B` to zero makes the added update exactly zero at step zero, so the adapter initially behaves identically to the trusted base model while gradients can still update `B` (and later `A`). `merge_and_unload()` computes the trained low-rank update, adds it into each base weight, removes adapter modules, and returns a normal base-model structure for inference with no LoRA indirection.
