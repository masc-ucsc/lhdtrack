// lhdtrack wrapper: exposes one DSLX standard-library operator as a top function.
import bfloat16;
fn bf16_mul(x: bfloat16::BF16, y: bfloat16::BF16) -> bfloat16::BF16 { bfloat16::mul(x, y) }
