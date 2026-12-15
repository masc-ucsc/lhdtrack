// lhdtrack wrapper: exposes one DSLX standard-library operator as a top function.
import float32;
fn fp32_mul(x: float32::F32, y: float32::F32) -> float32::F32 { float32::mul(x, y) }
