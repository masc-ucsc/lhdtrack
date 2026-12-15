// lhdtrack wrapper: exposes one DSLX standard-library operator as a top function.
import float64;
fn fp64_add(x: float64::F64, y: float64::F64) -> float64::F64 { float64::add(x, y) }
